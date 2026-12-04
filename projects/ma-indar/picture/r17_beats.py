"""Ma-Indar round 17: 1:00-2:55 rebuilt on the round 16 notes (machinery: r15_world.py; WORLD_BEATS=r17_beats).

The notes (desk round 16, verbatim in rounds/video/notes_r16.json) and what answers them here:
- windows of footage over the map "feel goofy", the map "as background all this time ... distracting" → footage full
  frame, entering through its place on the map only when geography matters; the map only for places;
- "a bad unexpected frantic cut" at 1:21.5 → the opening's last image (the alert over Morocco) lets go in the same
  frame: the card fades, the dimming lifts, the camera moves on;
- the platforms map "boring" → the camera travels north to south as the twelve lights ignite; the tents footage folds
  into its place and the souk footage opens out of Safi;
- the Hespress photos → in depth (parallax), the alert history full frame, the camera moving onto each date;
- the calendar "like a powerpoint ... hard to focus on because of the background" → the timeline in depth on a clean
  ground: pictures standing on their dates, the camera travelling along time, the gap drawn on the ground;
- 2:15-2:28 "nothing happening ... boring", flickers → the war footage full frame (Polisario, Israel, Kyiv); the
  flicker fixed in editor/reliefmap.py;
- the dots of 2:42 "meaningless" → the camera travels Morocco north to south and each disaster appears as an icon;
- the phone with dots "goofy" → real footage of an SMS network jammed on New Year's night;
- the grain → gone (the spec's final finish is 'clean').
Maps never zoom past the raster's sharpness (R ≤ 4500 at 1920: Natural Earth is 1.8 km a pixel; round 16: "blurry").
"""
R = '.cache/research/'
CLIP = {
    'tents': '.cache/clips/06_c_ksar_el_kebir_2m_2zgSFNfB_sU.mp4',
    'safi': '.cache/clips/05_c_safi_floods_snrt_18vaUneWHbc.mp4',
    'baraka': R + 's2b_evidence/clips/05_b_baraka_lesiteinfo_x8j5kkf.mp4',
    'casa_street': R + 's2b_evidence/clips/03_a_casablanca_street_x8f8uic.mp4',
    'unsc': R + 's2b_evidence/clips/12_d_minurso_worldwire_xbsu1t2.mp4',
    'polisario': '.cache/clips/09_e_polisario_al24_AmU7ULVMPSY.mp4',
    'israel': R + 's3_war/clips/01_a_israel_phone_6yv4H2YE5gU.mp4',
    'kyiv': R + 's3_war/clips/06_b_ukraine_kyiv_voa_20220225.mp4',
    'radar': R + 's3_war/clips/10_d_radar_patriot_dvids876843.mp4',
    'sms': R + 's4_sms/clips/08_b_sms_congestion_xge25q.mp4',
}
IMG = {'room': R + 's2b_evidence/images/02_c_hespress_ma_indar_office.jpeg',
       'room2': R + 's2b_evidence/images/03_c_hespress_ma_indar_office2.jpeg',
       'history': R + 's2b_evidence/images/07_c_hespress_ma_indar_8.jpg'}
KSAR = {'scale': 1.25, 'x': 0.0, 'y': 0.0}; SAFI = {'scale': 1.3, 'x': 0.3, 'y': 0.6}
PL = {'ksar': (-5.905, 35.005), 'safi': (-9.237, 32.30), 'casa': (-7.59, 33.57), 'rabat': (-6.84, 34.02),
      'israel': (34.9, 31.6), 'kyiv': (30.52, 50.45), 'taiwan': (121.0, 23.8)}
PLATFORMS = [(-5.80, 35.77, 'طنجة', 'l'), (-1.91, 34.68, 'وجدة', 'r'), (-6.72, 34.05, 'سلا', 'l'), (-5.00, 34.03, 'فاس', 'r'),
             (-7.59, 33.57, 'الدار البيضاء', 'l'), (-6.36, 32.34, 'بني ملال', 'r'), (-4.43, 31.93, 'الرشيدية', 'r'),
             (-8.01, 31.63, 'مراكش', 'r'), (-9.60, 30.43, 'أكادير', 'l'), (-10.06, 28.99, 'كلميم', 'l'),
             (-13.20, 27.15, 'العيون', 'l'), (-15.96, 23.68, 'الداخلة', 'l')]

SCENES = {'s1b': (60.3, 73.75), 's2b': (81.72, 133.54), 's3': (133.54, 174.83)}
MADE = []
FULL = (0, 0, 1920, 1080)

CAMERA = [
    # the opening's platforms: north to south as the lights ignite, then towards Safi for the souk
    (60.3, -6.0, 34.4, 4500), (64.6, -6.0, 34.4, 4500), (68.4, -8.4, 30.4, 3700), (69.4, -9.1, 32.0, 4400), (73.75, -9.1, 32.0, 4400),
    # 2b: from the opening's last image (the alert over Morocco) to Casablanca, then Rabat
    (81.72, -8.3, 30.2, 2950), (86.5, -7.3, 33.2, 4300), (91.6, -7.2, 33.6, 4400), (92.9, -6.84, 34.0, 4500), (133.54, -6.84, 34.0, 4500),
    # 3: the world while footage plays; the globe for Israel, Ukraine, Taiwan; Morocco north to south for the disasters
    (146.6, 30.0, 40.0, 700), (148.4, 55.0, 33.0, 620), (153.6, 55.0, 33.0, 600),
    (160.8, -6.0, 34.6, 4300), (162.6, -6.4, 34.0, 4400), (164.6, -8.6, 31.0, 4300), (166.3, -9.3, 29.6, 4200),
    (167.7, -8.2, 31.0, 3000), (174.83, -8.0, 31.0, 3000),
]

ELEMENTS = []
E = ELEMENTS.extend


def at(k):
    lon, lat = PL[k]; return dict(lon=lon, lat=lat)


def clip(t0, t1, segs, **k):
    d = dict(kind='clip', t0=t0, t1=t1, rect=FULL, segs=segs, through=True, push=k.pop('push', 0.05), dim=0.0)
    d.update(k); return d


# ---- the opening minute, 60.3-73.75 (replaces its tents, platforms and souk plates) -------------------------------------
E([clip(60.3, 65.4, [(60.3, CLIP['tents'], 21.3, KSAR)], **at('ksar'), open=0.01, close=0.8, fold=True)])
for i, (lon, lat, name, side) in enumerate(PLATFORMS):
    E([dict(kind='pin', t0=66.6 + i * 0.15, t1=69.4, lon=lon, lat=lat, label=name, side=side, fout=0.4)])
E([clip(68.85, 73.75, [(68.85, CLIP['safi'], 294.4, dict(SAFI, speed=0.58))], **at('safi'), open=0.7, fold=False, sound=None)])

# ---- 2b the evidence, 81.72-133.54 -------------------------------------------------------------------------------------------
E([dict(kind='alertfade', t0=81.72, t1=83.0)])
E([dict(kind='pin', t0=83.4, t1=92.4, **at('casa'), label='الدار البيضاء · 26 يونيو 2026'),
   dict(kind='ring', t0=88.6, t1=92.4, **at('casa'), strength=0.9),
   dict(kind='pin', t0=91.4, t1=93.6, **at('rabat'), label='الرباط', side='t')])
E([clip(92.6, 104.6, [(92.6, CLIP['baraka'], 72.0, {'scale': 1.05}), (98.4, CLIP['baraka'], 114.0, {'scale': 1.15})], **at('rabat'),
        open=0.8, fold=False, label='نزار بركة · وزير التجهيز والماء', credit='LESITEINFO', sound=-24, push=0.04)])
E([dict(kind='parallax', t0=104.3, t1=107.3, img=IMG['room'], zoom=(1.02, 1.12), shift=(10, -2), focus=0.55, dof=6.0,
        credit='HESPRESS', fin=0.3, fout=0.3),
   dict(kind='parallax', t0=107.0, t1=112.5, img=IMG['room2'], zoom=(1.04, 1.13), shift=(-12, -2), focus=0.5, dof=6.0,
        credit='HESPRESS', fin=0.3, fout=0.3, z=1),
   dict(kind='photo', t0=112.2, t1=118.1, img=IMG['history'], credit='HESPRESS', z=2, fin=0.3, fout=0.3,
        start=(0.05, 0.02, 0.95, 0.62),
        focus=[(112.4, (0.12, 0.25, 0.50, 0.50), 1.0), (114.2, (0.52, 0.55, 0.86, 0.80), 1.0), (116.4, (0.08, 0.20, 0.92, 0.80), 1.4)],
        marks=[(113.1, (0.225, 0.372, 0.385, 0.405)), (114.9, (0.58, 0.69, 0.765, 0.727))])])
# the timeline in depth (clean ground): June's plan, July's tests, October's MINURSO, November's Polisario
E([dict(kind='ribbon', t0=117.4, t1=133.9, bg='clean', fin=0.5, fout=0.01, z_end=9.5,
        cam=[(117.8, -2.4), (118.6, -1.3), (119.6, -1.25), (120.6, -0.05), (121.4, 0.0), (122.9, 5.05), (123.8, 5.05), (124.5, 5.6), (125.3, 5.6), (127.4, -3.2), (130.6, -2.8), (133.6, 5.4)],
        months=[(1.5, 'يوليوز'), (3.05, 'غشت'), (4.6, 'شتنبر'), (6.1, 'أكتوبر'), (7.65, 'نونبر')],
        cards=[(1.25, CLIP['casa_street'], 101.0, '26 يونيو', 'كازا', 118.0),
               (2.45, IMG['history'], None, '16 و23 يوليوز', 'التجارب', 119.6),
               (7.55, CLIP['unsc'], 22.0, 'آخر أكتوبر', 'المينورسو', 122.4),
               (8.10, CLIP['polisario'], 38.0, '10 نونبر', 'البوليساريو', 123.8)],
        spans=[(2.45, 7.55, 125.6)])])

# ---- 3 war or disasters, 133.54-174.83 --------------------------------------------------------------------------------------
E([clip(133.54, 136.8, [(133.54, CLIP['polisario'], 38.0, {'scale': 1.25, 'x': 1.0, 'y': 1.0})], open=0.01, fold=False, credit='AL24 NEWS',
        fin=0.01, fout=0.3),
   clip(136.5, 141.4, [(136.5, CLIP['israel'], 36.0, {'scale': 1.1})], open=0.01, fold=False, fin=0.3, fout=0.3),
   clip(141.1, 148.3, [(141.1, CLIP['kyiv'], 15.0, {'scale': 1.2, 'x': 0.0, 'y': 0.5}), (144.4, CLIP['kyiv'], 22.0, {'scale': 1.2, 'x': 0.0, 'y': 0.5})],
        **at('kyiv'), open=0.01, close=0.9, fold=True, credit='VOA', sound=-26)])
for t, k, name, side in ((148.9, 'israel', 'إسرائيل', 'r'), (150.4, 'kyiv', 'أوكرانيا', 't'), (151.9, 'taiwan', 'تايوان', 'b')):
    E([dict(kind='pin', t0=t, t1=153.8, **at(k), label=name, side=side), dict(kind='ring', t0=t, t1=153.8, **at(k), col='red', strength=0.8)])
E([clip(153.9, 157.4, [(153.9, CLIP['radar'], 5.0, {'scale': 1.1})], open=0.01, fold=False, credit='DVIDS', fin=0.3, fout=0.3),
   dict(kind='chain', t0=157.2, t1=161.3, bg='clean', fin=0.3, fout=0.5,
        nodes=[('radar', 157.4, 'رادارات الجيش'), ('tower', 158.0, 'ما إنذار'), ('shelter', 159.3, 'ملاجئ للناس')], gap=440)])
E([dict(kind='icons', t0=161.4, t1=167.9, items=[
    (162.0, -5.905, 35.005, 'flood', 'القصر الكبير'), (162.6, -5.45, 35.25, 'fire', None),
    (163.5, -9.237, 32.30, 'flood', 'آسفي'), (164.3, -8.39, 31.06, 'quake', 'الحوز'),
    (165.1, -7.98, 29.74, 'flood', 'طاطا'), (165.8, -10.06, 28.99, 'flood', 'كلميم')])])
E([clip(167.7, 174.83, [(167.7, CLIP['sms'], 61.0, {'scale': 1.3, 'x': 0.5, 'y': 0.0})], open=0.01, fold=False, fin=0.3, fout=0.01,
        credit='FRANCE TÉLÉVISIONS', sound=-24)])
