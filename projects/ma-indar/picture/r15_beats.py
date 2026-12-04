"""Ma-Indar round 15: the choreography of scenes 2b-9 (the machinery: r15_world.py). Times are the voice's (s).

Brief (lesson 66, the user on round 14: "a good video uses clips when necessary and explains using animation"):
- the feeling: an effortless watch; the viewer always knows where they are (one world, one phone);
- the one idea per scene, drawn as it is said; footage only for proof or weight, held 5-8 s, opening from its place;
- text: places and dates, names and roles; nothing the narrator says is typed (r4);
- sound: the voice, each clip's own sound under it, room tone; the score later.
"""
R = '.cache/research/'
CLIP = {
    'baraka': R + 's2b_evidence/clips/05_b_baraka_lesiteinfo_x8j5kkf.mp4',
    'israel': R + 's3_war/clips/01_a_israel_phone_6yv4H2YE5gU.mp4',
    'marathon': R + 's4_sms/clips/16_c_uk_marathon_crowd_x8kcckl.mp4',
    'village': R + 's5_myths/clips/04_d_aitbouguemez_intro_cCOkS_d9t_M.mp4',
    'bd': R + 's6_s7_disasters/clips/04_a_bangladesh_reuters_xzxjvp.mp4',
    'ksar': '.cache/clips/06_c_ksar_el_kebir_2m_2zgSFNfB_sU.mp4',
    'larache': R + 's6_s7_disasters/clips/11_c_larache_fire_afp_x8cidh9.mp4',
    'larache2': R + 's6_s7_disasters/clips/10_c_larache_fire_afp_x8chmd1.mp4',
    'tata': R + 's6_s7_disasters/clips/14_d_tata_afp_x95chem.mp4',
    'bulletin': '.cache/clips/02_a_2m_orange_warning_ljNLqOKqGU4.mp4',
    'safi': '.cache/clips/05_c_safi_floods_snrt_18vaUneWHbc.mp4',
    'cctv': '.cache/clips/03_b_haouz_cctv_bbc_XpFQLS99cFQ.mp4',
    'japan': R + 's6_s7_disasters/clips/09_b_japan_eew_2021_x849hmf.mp4',
    'kgmb': R + 's8_s9_hawaii_valencia/clips/01_a_hawaii_eas_kgmb_archive.mp4',
    'uk': R + 's4_sms/clips/14_c_uk_alert_inews_x8kcxxl.mp4',
    'paiporta': R + 's8_s9_hawaii_valencia/clips/test_rtve_paiporta.mp4',
    'medi1': R + 'yt/07_d_maindar_announce_medi1_kHxYLWby_bY.mp4',
    'medi1_test': R + 'yt/08_d_maindar_test_medi1_sqCQgdWls0E.mp4',
}
IMG = {
    'room': R + 's2b_evidence/images/02_c_hespress_ma_indar_office.jpeg',
    'room2': R + 's2b_evidence/images/03_c_hespress_ma_indar_office2.jpeg',
    'history': R + 's2b_evidence/images/07_c_hespress_ma_indar_8.jpg',
    'scam': R + 's5_myths/images/02_b_le360_phishing_sms.jpeg',
    'un': R + 's6_s7_disasters/images/01_a_ew4all_2026_report_cover.png',
    'guelmim': '.cache/photos/guelmim.jpg',
    'mazon': R + 's8_s9_hawaii_valencia/images/08_carlos_mazon_portrait.png',
    'communique': '.cache/assets/A054.png',
    'intersec': R + 's8_s9_hawaii_valencia/images/03_intersec_maindar_arabic.jpg',
    'barlamane': R + 's8_s9_hawaii_valencia/images/06_barlamane_maindar.png',
}
KSAR = {'scale': 1.25, 'x': 0.0, 'y': 0.0}; SAFI = {'scale': 1.3, 'x': 0.3, 'y': 0.6}; TOP = {'scale': 1.25, 'x': 0.5, 'y': 0.0}
PL = {'casa': (-7.59, 33.57), 'rabat': (-6.84, 34.02), 'israel': (34.9, 31.6), 'kyiv': (30.52, 50.45), 'taiwan': (121.0, 23.8),
      'ksar': (-5.905, 35.005), 'larache': (-5.45, 35.12), 'guelmim': (-10.06, 28.99), 'tata': (-7.98, 29.74),
      'safi': (-9.237, 32.30), 'haouz': (-8.39, 31.06), 'bouguemez': (-6.47, 31.73), 'bangladesh': (90.4, 22.6),
      'honolulu': (-157.86, 21.31), 'pickering': (-79.07, 43.81), 'london': (-0.13, 51.5), 'valencia': (-0.38, 39.47),
      'paris': (2.35, 48.86), 'japan': (139.7, 35.7)}
MOR = (-7.6, 30.9, 2900)

SCENES = {'s2b': (81.72, 133.54), 's3': (133.54, 174.83), 's4': (174.83, 257.31), 's5': (257.31, 359.44),
          's6': (359.44, 398.04), 's7': (398.04, 528.75), 's8': (528.75, 581.09), 's9': (581.09, 664.57)}
# made shots that stay plates of their own (full_shots.py); the world is not drawn under them
MADE = [(117.8, 130.6, 'calendar'), (174.83, 229.6, 'explainer'), (339.2, 350.8, 'settings'), (408.9, 418.4, 'zone_ksar'),
        (432.2, 438.4, 'zone_larache'), (461.8, 466.8, 'zone_tata'), (477.3, 483.8, 'zone_safi')]

CAMERA = [
    # 2b the evidence: from the opening's Morocco into Casablanca and Rabat
    (81.72, -8.3, 30.2, 2700), (86.5, -7.3, 33.5, 15000), (103.4, -7.1, 33.7, 17500), (117.8, -7.0, 33.75, 18000),
    (130.6, -8.3, 30.2, 2700),
    # 3 war or disasters: out to the Mediterranean, then the world, then home
    (133.0, -8.0, 30.5, 2800), (136.5, 4.0, 32.0, 1500), (141.1, 8.0, 32.5, 1400), (148.6, 55.0, 33.0, 620),
    (160.3, 55.0, 33.0, 600), (163.2, *MOR), (174.83, -7.4, 31.2, 3100),
    # 4 after the explainer: the phone over Casablanca
    (229.6, -7.5, 33.5, 16000), (257.31, -7.5, 33.5, 17000),
    # 5 myths: the phone; the High Atlas for the villages
    (311.0, -7.5, 33.5, 17000), (313.0, -6.6, 31.75, 16000), (321.3, -6.5, 31.8, 17000), (323.0, -7.5, 33.5, 17000),
    (350.8, -7.5, 33.5, 17000), (356.0, 40.0, 22.0, 520),
    # 6 the lives at stake: the world, then back to Morocco's disasters
    (364.0, 70.0, 22.0, 560), (386.4, 20.0, 28.0, 600), (390.0, *MOR), (396.5, -7.2, 31.6, 3200),
    # 7 Morocco's disasters, one by one
    (398.04, -5.9, 35.0, 26000), (423.2, -5.9, 35.0, 27000), (425.0, -5.45, 35.1, 26000), (441.8, -5.5, 35.1, 27000),
    (444.5, -10.0, 29.1, 18000), (453.0, -10.0, 29.1, 19000), (454.5, -8.0, 29.75, 20000), (466.6, -8.0, 29.75, 21000),
    (468.0, -9.2, 32.3, 26000), (484.0, -9.2, 32.3, 27000), (486.0, *MOR), (498.0, -7.6, 30.9, 3000),
    (499.5, -8.25, 31.15, 22000), (508.4, -8.2, 31.2, 23000), (510.0, *MOR), (514.6, -7.6, 30.9, 3100),
    (518.6, -40.0, 28.0, 650), (524.0, -120.0, 25.0, 700), (528.6, -157.9, 21.3, 7000),
    # 8 Hawaii, Canada, Britain
    (536.0, -157.9, 21.3, 7500), (567.0, -157.9, 21.3, 7500), (569.0, -79.1, 43.8, 9000), (573.4, -79.1, 43.8, 9500),
    (575.2, -1.5, 52.5, 6500), (581.09, -1.5, 52.5, 7000),
    # 9 Valencia, near us; then Morocco's open questions
    (583.6, -0.4, 39.45, 9000), (586.4, -0.4, 39.45, 9500), (588.4, -3.5, 36.6, 4400), (601.9, -3.5, 36.6, 4500),
    (614.4, -3.5, 36.6, 4500), (617.0, *MOR), (652.0, -7.5, 31.0, 3000), (653.5, -6.9, 33.9, 14000), (657.0, -6.9, 33.9, 15000),
    (659.0, -4.0, 35.5, 4200), (664.57, -4.0, 35.5, 4300),
]


def pin(t0, t1, key, label=None, side='b', col=None, ring=False):
    lon, lat = PL[key]; out = [dict(kind='pin', t0=t0, t1=t1, lon=lon, lat=lat, label=label, side=side, col=col)]
    if ring:
        out.append(dict(kind='ring', t0=t0, t1=min(t1, t0 + 4.5), lon=lon, lat=lat, col=col))
    return out


def at(key):
    lon, lat = PL[key]; return dict(lon=lon, lat=lat)


BIG = (220, 110, 1480, 833)          # the usual window: most of the frame, the world still around it
ELEMENTS = []
E = ELEMENTS.extend

# ---- 2b the evidence (81.72-133.54): solving a case ---------------------------------------------------------------------
E(pin(82.4, 92.6, 'casa', 'الدار البيضاء · 26 يونيو 2026'))
E([dict(kind='ring', t0=88.6, t1=92.6, **at('casa'), strength=0.9)])                      # "يوصل ديريكت للتلفونات"
E(pin(92.4, 103.6, 'rabat', 'الرباط', side='t'))
E([dict(kind='clip', t0=92.7, t1=103.8, **at('rabat'), rect=BIG, segs=[(92.7, CLIP['baraka'], 72.0)],
        label='نزار بركة · وزير التجهيز والماء', credit='LESITEINFO', sound=-24)])
# the proof: Hespress's photos laid down; then into the alert history, the two dates drawn round
E([dict(kind='card', t0=104.3, t1=112.4, img=IMG['room'], rect=(170, 150, 860, 574), credit='HESPRESS', dim=0.55),
   dict(kind='card', t0=107.0, t1=112.4, img=IMG['room2'], rect=(900, 330, 860, 574), credit='HESPRESS', z=1),
   dict(kind='card', t0=112.0, t1=117.9, img=IMG['history'], rect=(240, 210, 1440, 678), credit='HESPRESS', z=2, push=0.0,
        focus=[(112.2, (0.1, 0.28, 0.9, 0.80))], marks=[(113.0, (0.225, 0.372, 0.385, 0.405)), (114.7, (0.58, 0.69, 0.765, 0.727))])])

# ---- 3 war or disasters (133.54-174.83): an honest challenge --------------------------------------------------------------
E(pin(148.9, 153.8, 'israel', 'إسرائيل', 'r', ring=True))
E(pin(150.4, 153.8, 'kyiv', 'أوكرانيا', 't', ring=True))
E(pin(151.9, 153.8, 'taiwan', 'تايوان', 'b', ring=True))
E([dict(kind='clip', t0=149.0, t1=153.8, **at('israel'), rect=(80, 100, 640, 360), segs=[(149.0, CLIP['israel'], 36.0)], dim=0.1)])
E([dict(kind='chain', t0=153.9, t1=161.2, nodes=[('tower', 154.2, 'ما إنذار'), ('radar', 156.6, 'رادارات الجيش'),
                                                 ('shelter', 159.2, 'ملاجئ للناس')], gap=440)])
for i, k in enumerate(['haouz', 'safi', 'ksar', 'larache', 'guelmim', 'tata']):
    E(pin(162.2 + i * 0.3, 167.6, k))
E([dict(kind='phone', t0=167.7, t1=174.83, states=[(167.7, 'lock', {}), (169.4, 'dots', {})], fout=0.6)])

# ---- 4 after the explainer (229.6-257.31): what the alert looks like -----------------------------------------------------
PH4 = (500, 70, 460, 940)
E([dict(kind='phone', t0=229.6, t1=257.31, rect=PH4, fin=0.7, shake=[(248.2, 9)],
        states=[(229.6, 'lock', {}), (233.4, 'alert', {'lang': 'ar'}), (239.4, 'alert', {'lang': 'fr', 'enter': False}),
                (240.6, 'alert', {'lang': 'en', 'enter': False}), (241.8, 'alert', {'lang': 'ar', 'enter': False}),
                (243.0, 'levels', {}), (247.9, 'alert', {'lang': 'ar', 'level': 3})])])
E([dict(kind='label', t0=239.4, t1=242.6, x=1260, y=560, text='العربية · Français · English', size=40, anchor='ls'),
   dict(kind='clip', t0=250.6, t1=257.31, rect=(1060, 200, 760, 428), segs=[(250.6, CLIP['marathon'], 16.0, {'scale': 1.2})],
        credit='THE INDEPENDENT', sound=-16, dim=0.0)])

# ---- 5 myths and questions (257.31-359.44): quick myth, then fact -----------------------------------------------------------
SM = (520, 70, 460, 940); FP = (1120, 300, 280, 560)
E([dict(kind='phone', t0=257.31, t1=296.0, rect=SM, fin=0.4,
        states=[(257.31, 'lock', {}), (269.8, 'alert', {'lang': 'ar'}), (280.4, 'image', {'img': IMG['scam'], 'credit': 'LE360'})],
        caption='تيليفون جديد', cap_t=257.6),
   dict(kind='phone', t0=257.8, t1=280.5, type='feature', rect=FP, states=[(257.8, 'feature', {'sms_at': 15.6})],
        caption='تيليفون قديم', cap_t=258.0),
   dict(kind='label', t0=281.0, t1=295.5, x=1180, y=1030, text='', size=1),
   dict(kind='mark', t0=0, t1=0)])
E([dict(kind='phone', t0=296.0, t1=311.6, rect=SM, fin=0.01, cross=(304.3, 307.0),
        states=[(296.0, 'image', {'img': IMG['scam'], 'credit': 'LE360'}), (297.0, 'off', {}), (307.1, 'lock', {'status': {'airplane': True}}),
                (309.0, 'lock', {'status': {'bars': 0}})])])
E(pin(312.6, 321.0, 'bouguemez', 'آيت بوكماز', 'b'))
E([dict(kind='clip', t0=312.8, t1=316.6, **at('bouguemez'), rect=(1060, 140, 760, 428), segs=[(312.8, CLIP['village'], 26.0)], dim=0.15),
   dict(kind='phone', t0=316.1, t1=321.6, rect=SM, states=[(316.1, 'langs', {})], fin=0.5)])
E([dict(kind='phone', t0=322.1, t1=339.4, rect=(380, 70, 460, 940), states=[(322.1, 'lock', {'status': {'sim': False}}),
                                                                       (326.8, 'alert', {'lang': 'ar', 'status': {'sim': False}})],
        caption='أندرويد · بلا كارط', cap_t=322.6),
   dict(kind='phone', t0=322.4, t1=339.4, rect=(1080, 70, 460, 940), states=[(322.4, 'lock', {'status': {'sim': False}})],
        cross=330.6, caption='آيفون · بلا كارط', cap_t=322.8)])
E([dict(kind='phone', t0=335.3, t1=339.4, type='feature', rect=(820, 330, 280, 560), states=[(335.3, 'feature', {'sms_at': 99})],
        cross=336.2, z=2)])
for k, lon_lat in [('japan', None), ('bangladesh', None)]:
    pass

# ---- 6 the lives at stake (359.44-398.04): weight -----------------------------------------------------------------------------
E([dict(kind='card', t0=359.6, t1=364.2, img=IMG['un'], rect=(700, 70, 520, 735), credit='UNDRR · WMO', contain=True)])
E(pin(364.2, 377.8, 'bangladesh', 'بنغلاديش', 'b'))
E([dict(kind='clip', t0=364.4, t1=377.8, **at('bangladesh'), rect=BIG, segs=[(364.4, CLIP['bd'], 42.0), (370.9, CLIP['bd'], 9.0)],
        credit='REUTERS', sound=-20)])
for i, k in enumerate(['japan', 'bangladesh', 'paris', 'honolulu', 'london']):
    E(pin(378.4 + i * 0.5, 386.2, k))
for i, (k, lab, side) in enumerate([('ksar', 'القصر الكبير', 'r'), ('larache', None, 't'), ('guelmim', 'كلميم', 'l'),
                                    ('tata', 'طاطا', 'r'), ('safi', 'آسفي', 'l'), ('haouz', 'الحوز', 'r')]):
    E(pin(391.4 + i * 0.5, 398.0, k, lab, side))

# ---- 7 Morocco's disasters, one by one (398.04-528.75): sharpening ----------------------------------------------------------
E([dict(kind='clip', t0=398.2, t1=408.7, **at('ksar'), rect=BIG, segs=[(398.2, CLIP['ksar'], 93.0, KSAR), (404.3, CLIP['ksar'], 16.0, KSAR)],
        label='القصر الكبير · 2026', credit='2M', sound=-22),
   dict(kind='ring', t0=418.6, t1=423.4, **at('ksar'), strength=0.9, size=200),     # "فثواني": the message, not a crier
   dict(kind='clip', t0=424.2, t1=432.2, **at('larache'), rect=BIG, segs=[(424.2, CLIP['larache'], 3.0, {'scale': 1.35, 'x': 0.6, 'y': 1.0})],
        label='العرائش · 2022', credit='AFP', sound=-20, close=0.01, fold=False),
   dict(kind='ring', t0=438.6, t1=441.6, **at('larache'), strength=0.8, size=200),
   dict(kind='card', t0=446.9, t1=453.2, **at('guelmim'), img=IMG['guelmim'], rect=BIG, label='كلميم · 2014', credit='HESPRESS'),
   dict(kind='clip', t0=453.4, t1=461.8, **at('tata'), rect=BIG, segs=[(453.4, CLIP['tata'], 12.0, {'scale': 1.25, 'x': 1.0, 'y': 1.0}),
                                                                       (458.4, CLIP['bulletin'], 7.0, {'scale': 1.5, 'x': 0.55, 'y': 0.3})],
        label='طاطا · 2024', credit='AFP · 2M', sound=-22, close=0.01, fold=False),
   dict(kind='clip', t0=467.0, t1=477.3, **at('safi'), rect=BIG, segs=[(467.0, CLIP['safi'], 50.0, SAFI), (471.5, CLIP['safi'], 64.0, SAFI)],
        label='آسفي · 14 دجنبر 2025', credit='SNRT NEWS', sound=-20, close=0.01, fold=False),
   dict(kind='clip', t0=486.6, t1=492.0, rect=(0, 0, 1920, 1080), segs=[(486.6, CLIP['cctv'], 4.0, {'scale': 1.35, 'x': 0.45, 'y': 0.5})],
        credit='CCTV · VIA BBC NEWS ARABIC', sound=-8, fold=False, dim=0.9),
   dict(kind='clip', t0=492.0, t1=498.2, rect=BIG, segs=[(492.0, CLIP['japan'], 50.0, {'scale': 1.0})], label='اليابان', credit='NHK',
        sound=-22, open=0.01)])
for k in ('ksar', 'larache', 'guelmim', 'tata', 'safi'):
    E(pin(398.04, 498.0, k))
# Al Haouz: the first shock, the aftershocks, where to go
E([dict(kind='pin', t0=499.0, t1=508.6, **at('haouz'), label='مركز الزلزال', side='b', col='red'),
   dict(kind='ring', t0=499.0, t1=502.0, **at('haouz'), col='red', strength=1.0, size=220)])
for i, (lon, lat) in enumerate([(-8.30, 31.12), (-8.48, 31.00), (-8.20, 30.98)]):
    E([dict(kind='ring', t0=502.0 + i * 0.7, t1=505.5 + i * 0.7, lon=lon, lat=lat, col='red', strength=0.6, size=110)])
for (lon0, lat0), (lon1, lat1), t in [((-8.18, 30.99), (-8.24, 31.21), 504.6), ((-8.43, 30.99), (-8.24, 31.21), 505.0),
                                      ((-7.97, 31.05), (-7.98, 31.25), 505.4)]:
    E([dict(kind='arc', t0=t, t1=508.6, lon0=lon0, lat0=lat0, lon1=lon1, lat1=lat1)])
E([dict(kind='pin', t0=505.6, t1=508.6, lon=-8.24, lat=31.21, label='مخيمات الإيواء', side='t')])
for i, k in enumerate(['ksar', 'larache', 'guelmim', 'tata', 'safi', 'haouz']):
    E([dict(kind='ring', t0=509.6 + i * 0.25, t1=513.8, **at(k), strength=0.7)])
E(pin(528.4, 536.6, 'honolulu', 'هاواي · 13 يناير 2018'))

# ---- 8 Hawaii (528.75-581.09): the emotional peak ------------------------------------------------------------------------------
E([dict(kind='phone', t0=536.9, t1=558.8, rect=(420, 70, 460, 940), shake=[(537.8, 10)],
        states=[(536.9, 'lock', {}), (537.6, 'alert', {'lang': 'hawaii'})]),
   dict(kind='clip', t0=546.2, t1=552.0, rect=(1040, 200, 780, 439), segs=[(546.2, CLIP['kgmb'], 30.0, {'scale': 1.9, 'x': 0.5, 'y': 0.0})],
        credit='KGMB · INTERNET ARCHIVE', sound=-20, dim=0.0),
   dict(kind='menu', t0=558.9, t1=566.8, pick=3, pick_at=561.8, yes_at=563.0,
        items=['AMBER ALERT (CAE) - KAUAI COUNTY ONLY', 'DRILL - PACOM (CDW) - STATE ONLY', 'HIGH SURF WARNING (SPS)',
               'PACOM (CDW) - STATE ONLY', 'TSUNAMI WARNING (CEM) - STATE ONLY'])])
E(pin(568.6, 573.4, 'pickering', 'كندا · 2020', col='red', ring=True))
E(pin(574.8, 581.0, 'london', 'بريطانيا · 2023', ring=True))
E([dict(kind='clip', t0=575.4, t1=580.8, **at('london'), rect=(1100, 150, 720, 405), segs=[(575.4, CLIP['uk'], 20.0)], credit='INEWS', dim=0.15)])

# ---- 9 Valencia and transparency (581.09-664.57): anger, then open questions --------------------------------------------------
E(pin(583.4, 601.8, 'valencia', 'فالنسيا · 29 أكتوبر 2024', 'r', col='red', ring=True))
E(pin(587.6, 601.8, 'rabat', None))
E([dict(kind='arc', t0=587.6, t1=601.8, lon0=PL['rabat'][0], lat0=PL['rabat'][1], lon1=PL['valencia'][0], lat1=PL['valencia'][1]),
   dict(kind='day', t0=589.9, t1=601.6, warn_at=591.2, warn_label='نشرات التحذير من الصباح', alert_at=599.7, dim=0.45),
   dict(kind='clip', t0=601.9, t1=608.4, **at('valencia'), rect=BIG, segs=[(601.9, CLIP['paiporta'], 26.0, TOP), (605.1, CLIP['paiporta'], 70.0, TOP)],
        credit='RTVE', sound=-20),
   dict(kind='card', t0=608.5, t1=613.9, img=IMG['mazon'], rect=(760, 170, 400, 403), dim=0.55),
   dict(kind='label', t0=609.0, t1=613.7, x=960, y=660, text='كارلوس مازون · رئيس حكومة فالنسيا', size=40),
   dict(kind='clip', t0=619.2, t1=624.1, rect=BIG, segs=[(619.2, CLIP['medi1'], 26.0, {'scale': 1.3, 'x': 0.5, 'y': 0.0})], credit='MEDI1 TV',
        sound=-26),
   dict(kind='card', t0=624.2, t1=630.8, img=IMG['communique'], rect=BIG, label='وزارة الداخلية · 23 نونبر 2026', credit='MAROC.MA',
        focus=[(625.2, (0.22, 0.10, 0.78, 0.415))], push=0.0),
   dict(kind='arc', t0=631.0, t1=638.7, lon0=PL['paris'][0], lat0=PL['paris'][1], lon1=PL['rabat'][0], lat1=PL['rabat'][1]),
   dict(kind='card', t0=632.0, t1=638.8, img=IMG['intersec'], rect=(380, 120, 1160, 822), label='إنترسيك · 27 نونبر 2026', credit='INTERSEC'),
   dict(kind='card', t0=638.9, t1=647.0, img=IMG['barlamane'], rect=(400, 100, 1120, 840), credit='BARLAMANE'),
   dict(kind='clip', t0=647.1, t1=652.4, rect=BIG, segs=[(647.1, CLIP['medi1_test'], 14.0, {'scale': 1.3, 'x': 0.5, 'y': 0.0})],
        credit='MEDI1 TV', sound=-26),
   dict(kind='zone', t0=653.6, t1=657.4, lon=-6.84, lat=34.0, rx=0.22, ry=0.16, col='red')])
E(pin(631.0, 638.7, 'paris', 'فرنسا', 't'))
E(pin(653.4, 657.4, 'rabat', 'الرباط'))
E([dict(kind='ring', t0=657.6, t1=662.5, **at('valencia'), col='red', strength=0.7)])

ELEMENTS[:] = [e for e in ELEMENTS if e.get('kind') != 'mark' and not (e.get('kind') == 'label' and not e.get('text'))]
