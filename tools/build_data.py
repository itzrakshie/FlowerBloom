"""Writes data/translations.json. Edit a phrase here, then run: python tools/build_data.py"""
import json, pathlib
RAW = """
English|I love you;Spanish|Te quiero;French|Je t’aime;German|Ich liebe dich;Italian|Ti amo;Portuguese|Eu te amo;Dutch|Ik hou van je
Swedish|Jag älskar dig;Danish|Jeg elsker dig;Norwegian|Jeg elsker deg;Icelandic|Ég elska þig;Faroese|Eg elski teg;Finnish|Minä rakastan sinua;Estonian|Ma armastan sind
Latvian|Es tevi mīlu;Lithuanian|Aš tave myliu;Polish|Kocham cię;Czech|Miluji tě;Slovak|Ľúbim ťa;Slovenian|Ljubim te;Croatian|Volim te
Serbian|Волим те;Macedonian|Те сакам;Bulgarian|Обичам те;Russian|Я тебя люблю;Ukrainian|Я тебе кохаю;Belarusian|Я цябе кахаю;Romanian|Te iubesc
Hungarian|Szeretlek;Albanian|Të dua;Greek|Σ’ αγαπώ;Maltese|Inħobbok;Welsh|Rwy’n dy garu di;Irish|Tá grá agam duit;Scottish Gaelic|Tha gaol agam ort
Breton|Da garout a ran;Basque|Maite zaitut;Catalan|T’estimo;Galician|Quérote;Corsican|Ti tengu caru;Occitan|T’aimi;Luxembourgish|Ech hunn dech gär
West Frisian|Ik hâld fan dy;Swiss German|Ich liebi di;Latin|Te amo;Esperanto|Mi amas vin;Afrikaans|Ek het jou lief;Yiddish|איך האָב דיך ליב;Hebrew|אני אוהב אותך
Arabic|أحبك;Persian|دوستت دارم;Urdu|میں تم سے پیار کرتا ہوں;Pashto|زه له تا سره مینه لرم;Kurdish|Ez hej te dikim;Uyghur|مەن سىزنى ياخشى كۆرىمەن;Turkish|Seni seviyorum
Azerbaijani|Mən səni sevirəm;Kazakh|Мен сені жақсы көремін;Kyrgyz|Мен сени сүйөм;Uzbek|Men seni sevaman;Turkmen|Men seni söýýärin;Tatar|Мин сине яратам;Tajik|Ман туро дӯст медорам
Mongolian|Би чамд хайртай;Armenian|Ես քեզ սիրում եմ;Georgian|მიყვარხარ;Hindi|मैं तुमसे प्यार करता हूँ;Kannada|ನಾನು ನಿನ್ನನ್ನು ಪ್ರೀತಿಸುತ್ತೇನೆ;Tamil|நான் உன்னை காதலிக்கிறேன்;Telugu|నేను నిన్ను ప్రేమిస్తున్నాను
Malayalam|ഞാൻ നിന്നെ സ്നേഹിക്കുന്നു;Marathi|माझं तुझ्यावर प्रेम आहे;Gujarati|હું તને પ્રેમ કરું છું;Bengali|আমি তোমাকে ভালোবাসি;Assamese|মই তোমাক ভাল পাওঁ;Punjabi|ਮੈਂ ਤੈਨੂੰ ਪਿਆਰ ਕਰਦਾ ਹਾਂ;Odia|ମୁଁ ତୁମକୁ ଭଲ ପାଏ
Konkani|हांव तुजो मोग करतां;Nepali|म तिमीलाई माया गर्छु;Sanskrit|त्वयि स्निह्यामि;Sinhala|මම ඔයාට ආදරෙයි;Thai|ฉันรักคุณ;Lao|ຂ້ອຍຮັກເຈົ້າ;Khmer|ខ្ញុំស្រលាញ់អ្នក
Burmese|မင်းကိုချစ်တယ်;Tibetan|ང་ཁྱོད་ལ་དགའ།;Vietnamese|Anh yêu em;Mandarin Chinese|我爱你;Cantonese|我鍾意你;Japanese|愛してる;Korean|사랑해요
Indonesian|Aku cinta kamu;Malay|Saya sayang awak;Javanese|Aku tresna sliramu;Sundanese|Abdi bogoh ka anjeun;Filipino|Mahal kita;Cebuano|Gihigugma tika;Ilocano|Ay-ayatenka
Hmong|Kuv hlub koj;Hawaiian|Aloha wau iā ʻoe;Samoan|Ou te alofa ia te oe;Tongan|ʻOku ou ʻofa atu;Maori|Kei te aroha au ki a koe;Fijian|Au domoni iko;Tahitian|Ua here vau ia ʻoe
Tok Pisin|Mi laikim yu;Swahili|Nakupenda;Amharic|እወድሻለሁ;Oromo|Sin jaalladha;Somali|Waan ku jeclahay;Hausa|Ina son ka;Yoruba|Mo nífẹ̀ẹ́ rẹ
Igbo|A hụrụ m gị n’anya;Zulu|Ngiyakuthanda;Xhosa|Ndiyakuthanda;Sesotho|Kea u rata;Sepedi|Ke a go rata;Tsonga|Ndza ku rhandza;Shona|Ndinokuda
Chichewa|Ndimakukondani;Kinyarwanda|Ndagukunda;Lingala|Nalingi yo;Wolof|Dama la nopp;Twi|Me dɔ wo;Ewe|Melɔ̃ wò;Malagasy|Tiako ianao
Haitian Creole|Mwen renmen ou;Guarani|Rohayhu;Quechua|Munakuyki;Aymara|Munsmawa;Navajo|Ayóó’ánííníshní;Cherokee|ᎬᎨᏳᎢ;Greenlandic|Asavakkit
"""
# Phrases that match (ignoring punctuation/case) the Berlitz list fetched on 25 Dec 2026.
CHECKED = set("""English German Italian Danish Norwegian Icelandic Finnish Lithuanian Polish Czech Slovak Slovenian Croatian Serbian
Bulgarian Russian Belarusian Romanian Hungarian Maltese Basque Catalan Galician Corsican Luxembourgish Latin Afrikaans Arabic Persian
Pashto Kurdish Turkish Azerbaijani Kazakh Mongolian Armenian Georgian Burmese Korean Filipino Cebuano Hawaiian Fijian Swahili Oromo
Somali Zulu Xhosa Sesotho Sepedi Tsonga Chichewa Kinyarwanda Ewe Haitian_Creole Guarani Aymara Navajo Hmong Thai Lao Khmer Swedish
French Welsh""".replace("Haitian_Creole","").split()) | {"Haitian Creole"}
rows = [dict(language=a, text=b, source="matches Berlitz list" if a in CHECKED else "not cross-checked")
        for line in RAW.strip().splitlines() for a, b in (x.split("|") for x in line.split(";"))]
out = pathlib.Path(__file__).resolve().parents[1] / "data/translations.json"
out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(rows), "languages;", sum(r["source"] != "not cross-checked" for r in rows), "cross-checked")
