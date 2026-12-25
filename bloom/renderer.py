"""OpenGL 3.3 renderer (moderngl). Runs headless (EGL) or on any desktop GPU."""
import numpy as np, moderngl
from . import shaders as S
from .typography import build_atlas
from .geometry import build
from .timeline import camera, title_alpha
from .titles import end_title

def perspective(fovy, aspect, near=0.25, far=80):
    f = 1 / np.tan(np.radians(fovy) / 2)
    return np.array([[f / aspect, 0, 0, 0], [0, f, 0, 0], [0, 0, (far + near) / (near - far), 2 * far * near / (near - far)], [0, 0, -1, 0]])

def look_at(eye, tgt):
    f = tgt - eye; f /= np.linalg.norm(f)
    r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f)
    M = np.eye(4); M[0, :3], M[1, :3], M[2, :3] = r, u, -f
    M[:3, 3] = -M[:3, :3] @ eye
    return M, r, u

def gl(m):
    return m.T.astype("f4").tobytes()

class Renderer:
    def __init__(self, cfg, ctx=None):
        if ctx is None:
            try:
                ctx = moderngl.create_standalone_context(require=330)
            except Exception:
                ctx = moderngl.create_standalone_context(require=330, backend="egl")
        self.ctx, self.cfg, q = ctx, cfg, cfg["q"]
        self.W, self.H = q["width"], q["height"]
        size = (self.W, self.H)
        atlas, rects = build_atlas()
        g = build(cfg, rects); self.phrases = g["phrases"]
        first = g["text"].reshape(self.phrases, -1, 20)[:, 0]; self.arrive = np.sort(first[:, 16] + first[:, 17])
        self.atlas = ctx.texture(atlas.size, 1, atlas.tobytes()); self.atlas.build_mipmaps()
        self.atlas.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); self.atlas.anisotropy = 8.0
        P = lambda v, f: ctx.program(vertex_shader=v, fragment_shader=f)
        self.ptext, self.pmesh = P(S.TEXT_VS, S.TEXT_FS), P(S.MESH_VS, S.MESH_FS)
        self.pshadow, self.pdust = P(S.MESH_VS, S.SHADOW_FS), P(S.DUST_VS, S.DUST_FS)
        self.pblur, self.ppost = P(S.QUAD_VS, S.BLUR_FS), P(S.QUAD_VS, S.POST_FS)

        def vao(prog, data, layout, idx=None):
            """layout: [(name or None, float count)] ; unused attributes are padded over."""
            fmt, names = [], []
            for name, n in layout:
                if name and name in prog and isinstance(prog[name], moderngl.Attribute):
                    fmt.append(f"{n}f"); names.append(name)
                else:
                    fmt.append(f"{n * 4}x")
            buf = ctx.buffer(data.astype("f4").tobytes())
            ib = None if idx is None else ctx.buffer(idx.astype("i4").tobytes())
            return ctx.vertex_array(prog, [(buf, " ".join(fmt), *names)], index_buffer=ib, index_element_size=4)

        tl = [("aPos", 3), ("aNrm", 3), ("aLocal", 2), ("aUV", 2), ("aCtr", 3), ("aCol", 3), ("aAnim", 4)]
        ml = [("aPos", 3), ("aNrm", 3), ("aCol", 3), ("aUV", 2), ("aReveal", 1), ("aKind", 1)]
        self.vtext = vao(self.ptext, g["text"], tl, g["tidx"])
        self.vmesh = vao(self.pmesh, g["mesh"], ml, g["midx"])
        self.vshadow = vao(self.pshadow, g["mesh"], ml, g["midx"])
        rng = np.random.default_rng(cfg["seed"] + 1)
        dust = np.c_[rng.uniform(-6, 6, cfg["effects"]["dust"]), rng.uniform(-6, 4, cfg["effects"]["dust"]),
                     rng.uniform(-6, 6, cfg["effects"]["dust"]), rng.random(cfg["effects"]["dust"])]
        self.vdust = vao(self.pdust, dust, [("aP", 4)])
        quad = np.array([-1, -1, 1, -1, -1, 1, 1, 1])
        self.vblur, self.vpost = vao(self.pblur, quad, [("p", 2)]), vao(self.ppost, quad, [("p", 2)])

        self.msaa = ctx.framebuffer(ctx.renderbuffer(size, 4, samples=q["samples"], dtype="f2"),
                                    ctx.depth_renderbuffer(size, samples=q["samples"]))
        self.scene = ctx.texture(size, 4, dtype="f2"); self.resolve = ctx.framebuffer(self.scene)
        small = (self.W // 4, self.H // 4)
        self.b1, self.b2 = ctx.texture(small, 4, dtype="f2"), ctx.texture(small, 4, dtype="f2")
        self.f1, self.f2 = ctx.framebuffer(self.b1), ctx.framebuffer(self.b2)
        for tx in (self.scene, self.b1, self.b2):
            tx.repeat_x = tx.repeat_y = False
        self.out = ctx.framebuffer(ctx.renderbuffer(size, 3))
        self.shadow = ctx.depth_texture((q["shadow"], q["shadow"])); self.shadow.compare_func = "<="
        self.shadow.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.shadow.repeat_x = self.shadow.repeat_y = False
        self.sfbo = ctx.framebuffer(depth_attachment=self.shadow)
        L = np.array([-0.55, 0.75, 0.45]); L /= np.linalg.norm(L)
        V, _, _ = look_at(L * 16 + [0, -1.5, 0], np.array([0, -1.5, 0.0]))
        O = np.diag([1 / 5.2, 1 / 5.2, -2 / 30, 1.0]); O[2, 3] = -1.0667
        self.lightVP = O @ V
        self.title = ctx.texture(size, 4, end_title(*size).tobytes())

    def _set(self, prog, **kw):
        for k, v in kw.items():
            if k in prog:
                if isinstance(v, bytes):
                    prog[k].write(v)
                else:
                    prog[k].value = v

    def render(self, t, cam=None, title=True, target=None):
        ctx, fx = self.ctx, self.cfg["effects"]
        eye, tgt = cam or camera(t)
        V, right, up = look_at(np.asarray(eye, float), np.asarray(tgt, float))
        VP = perspective(38, self.W / self.H) @ V
        common = dict(t=float(t), sway=fx["sway"])
        self.sfbo.use(); ctx.enable(moderngl.DEPTH_TEST); ctx.disable(moderngl.BLEND); ctx.clear(depth=1.0)
        self._set(self.pshadow, VP=gl(self.lightVP), **common); self.vshadow.render()

        self.msaa.use(); ctx.clear(0, 0, 0, 0, depth=1.0)
        self.shadow.use(1); self.atlas.use(0)
        lit = dict(shadowMap=1, lightVP=gl(self.lightVP), eye=tuple(float(x) for x in eye), VP=gl(VP))
        ctx.enable_direct(0x809E)                     # GL_SAMPLE_ALPHA_TO_COVERAGE
        self._set(self.pmesh, **lit, **common); self.vmesh.render()
        self._set(self.ptext, atlas=0, camR=tuple(right), camU=tuple(up), **lit, **common); self.vtext.render()
        ctx.disable_direct(0x809E)
        ctx.enable(moderngl.BLEND | moderngl.PROGRAM_POINT_SIZE); ctx.blend_func = moderngl.ONE, moderngl.ONE
        self.msaa.depth_mask = False
        self._set(self.pdust, VP=gl(VP), px=float(self.H), **common); self.vdust.render(moderngl.POINTS)
        self.msaa.depth_mask = True
        ctx.disable(moderngl.BLEND | moderngl.DEPTH_TEST)
        ctx.copy_framebuffer(self.resolve, self.msaa)

        w, h = self.f1.size
        self.f1.use(); self.scene.use(0); self._set(self.pblur, src=0, dir=(2.0 / w, 0.0), thresh=0.34)
        self.vblur.render(moderngl.TRIANGLE_STRIP)
        self.f2.use(); self.b1.use(0); self._set(self.pblur, dir=(0.0, 2.0 / h), thresh=0.0)
        self.vblur.render(moderngl.TRIANGLE_STRIP)

        out = target or self.out
        out.use(); self.scene.use(0); self.b2.use(1); self.title.use(2)
        self._set(self.ppost, scene=0, glow=1, title=2, bloom=fx["bloom"], grain=fx["grain"], t=float(t),
                  titleA=title_alpha(t) if title else 0.0, bg=tuple(self.cfg["colors"]["background"]))
        self.vpost.render(moderngl.TRIANGLE_STRIP)

    def frame(self, t, **kw):
        """RGB bytes, top row first."""
        self.render(t, **kw)
        raw = self.out.read(components=3, alignment=1)
        return np.frombuffer(raw, np.uint8).reshape(self.H, self.W, 3)[::-1].tobytes()
