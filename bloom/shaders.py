COMMON = """
uniform float t, sway;
vec3 wind(vec3 p){
  float h = clamp((p.y + 5.2) / 6.5, 0.0, 1.2);
  float r = length(p.xz);
  p.x += sway * (0.045*sin(t*0.9 + p.y*0.35) * h*h);
  p.z += sway * (0.030*sin(t*0.7 + 1.7) * h*h);
  p.y += sway * 0.018 * sin(t*1.3 + r*2.2 + p.x) * r * step(-0.6, p.y);   // petals breathe
  return p;
}
"""
LIGHT = """
uniform sampler2DShadow shadowMap; uniform mat4 lightVP; uniform vec3 eye;
const vec3 L = normalize(vec3(-0.55, 0.75, 0.45));
float shadow(vec3 p){
  vec4 q = lightVP*vec4(p,1.0); vec3 s = q.xyz/q.w*0.5+0.5;
  if(any(lessThan(s,vec3(0))) || any(greaterThan(s,vec3(1)))) return 1.0;
  vec2 px = 1.6/vec2(textureSize(shadowMap,0)); float a = 0.0;
  for(int i=-1;i<=1;i++) for(int j=-1;j<=1;j++) a += texture(shadowMap, vec3(s.xy+vec2(i,j)*px, s.z-0.004));
  return a/9.0;
}
vec3 shade(vec3 c, vec3 p, vec3 n){
  vec3 V = normalize(eye-p); if(dot(n,V)<0.0) n = -n;
  float dif = max(dot(n,L),0.0)*shadow(p);
  float back = max(dot(-n,L),0.0);                                   // light through thin petals
  float fill = max(dot(n, normalize(vec3(0.8,0.1,0.5))),0.0);
  float rim = pow(1.0-max(dot(n,V),0.0), 3.0);
  float ao = mix(0.62, 1.0, smoothstep(0.05, 1.3, length(p - vec3(0.0, 0.35, 0.0))));
  if(p.y < -0.5) ao = 1.0;
  return c*ao*(0.62 + 0.80*dif + 0.22*back + 0.22*fill) + c*rim*0.16 + vec3(0.06,0.03,0.09)*rim*c.r;
}
"""
TEXT_VS = "#version 330\n" + COMMON + """
in vec3 aPos, aNrm; in vec2 aLocal, aUV; in vec3 aCtr, aCol; in vec4 aAnim;
uniform mat4 VP; uniform vec3 camR, camU;
out vec2 uv; out vec3 col, pos, nrm; out float e, fade;
float hash(float n){ return fract(sin(n)*43758.5453); }
void main(){
  float delay=aAnim.x, dur=aAnim.y, s=aAnim.z, kind=aAnim.w;
  float p = clamp((t-delay)/dur, 0.0, 1.0);
  e = p<0.5 ? 4.0*p*p*p : 1.0-pow(-2.0*p+2.0,3.0)/2.0;
  uv = aUV; nrm = aNrm;
  if(kind < 0.5){
    float a = hash(s*91.7)*6.2831, rad = 0.8 + 4.6*sqrt(hash(s*17.3));
    vec3 home = vec3(cos(a)*rad, -3.2 + 6.8*hash(s*53.1), sin(a)*rad);
    home += 0.16*vec3(sin(t*0.5+s*40.0), sin(t*0.4+s*70.0), cos(t*0.45+s*20.0));
    float swirl = (1.0-e)*(1.0-e)*2.6*smoothstep(0.0,0.15,p);
    vec3 c = mix(home, aCtr, e);
    float cs=cos(swirl), sn=sin(swirl); c.xz = mat2(cs,sn,-sn,cs)*c.xz;
    float grow = 0.8 + 1.0*hash(s*13.1) + 2.6*step(0.988, hash(s*7.7));
    float tilt = (hash(s*71.3)-0.5)*0.5 + (1.0-e)*p*sin(s*40.0)*2.0;
    vec2 lc = mat2(cos(tilt),sin(tilt),-sin(tilt),cos(tilt))*aLocal;
    vec3 flying = c + (camR*lc.x + camU*lc.y)*grow;
    float m = smoothstep(0.55, 1.0, e);
    pos = mix(flying, wind(aPos), m);
    // the first few words glow into the dark; the rest join gradually
    float hero = step(hash(s*3.3), 0.012);
    flying = c + (camR*lc.x + camU*lc.y)*grow*(1.0 + 1.6*hero*(1.0-p));
    pos = mix(flying, wind(aPos), m);
    float born = hero > 0.5 ? 0.15 + 2.2*hash(s*9.1) : 1.2 + 6.0*pow(hash(s*5.9),0.6);
    float ambient = step(hash(s*11.9), 0.13) * smoothstep(born, born+1.1, t);
    fade = max(ambient, smoothstep(0.0,0.25,p));
    float tw = 0.75 + 0.25*sin(t*2.0+s*60.0);
    col = mix(vec3(1.0,0.50,0.68)*tw*(0.45+0.75*hash(s*29.0) + 0.9*hero), aCol, m);
  } else {
    pos = wind(aPos) - aNrm*0.05*(1.0-e);
    fade = e; col = aCol; e = 1.0;
  }
  gl_Position = VP*vec4(pos,1.0);
}
"""
TEXT_FS = "#version 330\n" + LIGHT + """
uniform sampler2D atlas;
in vec2 uv; in vec3 col, pos, nrm; in float e, fade; out vec4 o;
void main(){
  if(!gl_FrontFacing && e > 0.97) discard;          // never show mirrored writing
  float a = texture(atlas, uv, -0.35).r;
  a = clamp((a-0.45)*1.7+0.5, 0.0, 1.0);
  float d = length(eye-pos);
  float near = smoothstep(0.35, 1.4, d);
  a *= fade*near;
  if(a < 0.06) discard;
  vec3 lit = shade(col, pos, nrm)*1.22;
  vec3 c = mix(col*0.95, lit, smoothstep(0.6,1.0,e));
  o = vec4(c, a);
}
"""
MESH_VS = "#version 330\n" + COMMON + """
in vec3 aPos, aNrm, aCol; in vec2 aUV; in float aReveal, aKind;
uniform mat4 VP; out vec3 pos, nrm, col; out vec2 st; out float reveal;
void main(){ pos = wind(aPos); nrm=aNrm; col=aCol; st=aUV; reveal=aReveal; gl_Position = VP*vec4(pos,1.0); }
"""
MESH_FS = "#version 330\n" + LIGHT + """
uniform float t; in vec3 pos, nrm, col; in vec2 st; in float reveal; out vec4 o;
void main(){
  float a = smoothstep(reveal, reveal+1.1, t);
  if(a < 0.02) discard;
  float vein = 1.0 + 0.09*sin(st.x*46.0 + sin(st.y*9.0))*(1.0-st.y);
  o = vec4(shade(col*vein, pos, nrm), a);
}
"""
SHADOW_FS = "#version 330\nuniform float t; in float reveal; void main(){ if(t < reveal+0.5) discard; }"
DUST_VS = "#version 330\n" + COMMON + """
in vec4 aP; uniform mat4 VP; uniform float px; out float b;
void main(){
  vec3 p = aP.xyz + vec3(sin(t*0.13+aP.w*30.0)*0.4, mod(t*0.05*(0.5+aP.w),1.0)*0.8, cos(t*0.11+aP.w*50.0)*0.4);
  gl_Position = VP*vec4(p,1.0);
  gl_PointSize = clamp(px*(0.012+0.02*aP.w)/gl_Position.w, 1.0, 14.0);
  b = (0.25+0.75*aP.w)*(0.6+0.4*sin(t*1.1+aP.w*90.0));
}
"""
DUST_FS = "#version 330\nin float b; out vec4 o; void main(){ float d=length(gl_PointCoord-0.5)*2.0; o=vec4(vec3(1.0,0.76,0.72)*b*0.22*smoothstep(1.0,0.0,d),1.0);}"
QUAD_VS = "#version 330\nin vec2 p; out vec2 uv; void main(){ uv=p*0.5+0.5; gl_Position=vec4(p,0,1);}"
BLUR_FS = """#version 330
uniform sampler2D src; uniform vec2 dir; uniform float thresh; in vec2 uv; out vec4 o;
void main(){
  vec3 s = vec3(0); float w[5]=float[](0.227,0.1946,0.1216,0.054,0.016);
  for(int i=-4;i<=4;i++) s += max(texture(src, uv+dir*float(i)).rgb - thresh, 0.0)*w[abs(i)];
  o = vec4(s,1);
}"""
POST_FS = """#version 330
uniform sampler2D scene, glow, title; uniform float bloom, grain, t, titleA; uniform vec3 bg; in vec2 uv; out vec4 o;
float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)))*43758.5453); }
void main(){
  vec3 c = texture(scene, uv).rgb + texture(glow, uv).rgb*bloom;
  vec2 q = uv - vec2(0.5, 0.56);
  c += bg + vec3(0.016,0.004,0.014)*exp(-dot(q,q)*9.0);
  c = mix(c, 0.82 + (c-0.82)/(1.0+max(c-0.82,0.0)*4.0), step(0.82, c));
  c *= 1.0 - 0.45*smoothstep(0.35, 0.85, length((uv-0.5)*vec2(1.0,0.9)));
  c += (h(uv*1000.0 + fract(t))-0.5)*grain;
  vec4 T = texture(title, vec2(uv.x, 1.0-uv.y));
  c = mix(c, T.rgb, T.a*titleA);
  o = vec4(c*smoothstep(0.0,0.6,t),1);
}"""
