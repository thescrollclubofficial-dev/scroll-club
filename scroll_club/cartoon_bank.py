"""Ready-made code-drawn cartoons (strategy 37), used when Claude can't draw a new one.
Each one is drawn entirely with SVG shapes in one locked palette (see cartoon.py)."""

INK = 'stroke="#1b1b1b" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"'

ELEPHANT = (
    f'<g {INK}>'
    '<ellipse cx="20" cy="4" rx="280" ry="26" fill="#1b1b1b" opacity="0.18" stroke="none"/>'
    '<path d="M-205,-255 Q-255,-215 -238,-165" fill="none"/>'
    '<path d="M-170,-150 L-175,0 L-105,0 L-100,-150 Z" fill="#5e6b78"/>'
    '<path d="M60,-150 L55,0 L125,0 L130,-150 Z" fill="#5e6b78"/>'
    '<path d="M-215,-200 Q-222,-332 -60,-347 Q122,-357 172,-262 Q187,-170 132,-130 L-180,-125 Q-222,-140 -215,-200 Z" fill="#8e9aa6"/>'
    '<path d="M-120,-150 L-125,0 L-55,0 L-50,-150 Z" fill="#8e9aa6"/>'
    '<path d="M110,-150 L105,0 L175,0 L180,-150 Z" fill="#8e9aa6"/>'
    '<path d="M120,-300 Q152,-402 252,-392 Q332,-382 337,-300 Q342,-230 302,-205 L182,-200 Q120,-230 120,-300 Z" fill="#8e9aa6"/>'
    '<path d="M322,-262 Q367,-182 347,-92 Q342,-57 372,-52 L382,-82 Q367,-122 387,-192 Q397,-252 337,-302 Z" fill="#8e9aa6"/>'
    '<path d="M152,-332 Q90,-362 80,-282 Q85,-200 162,-215 Q192,-262 152,-332 Z" fill="#7a8794"/>'
    '<circle cx="265" cy="-320" r="11" fill="#1b1b1b" stroke="none"/>'
    '<path d="M246,-345 L284,-340" fill="none" stroke-width="7"/>'
    '<path d="M-100,-250 Q-40,-275 30,-262" fill="none" stroke-width="6" opacity="0.5"/>'
    '</g>')

POST = (f'<g {INK}><ellipse cx="0" cy="4" rx="60" ry="11" fill="#1b1b1b" opacity="0.18" stroke="none"/>'
        '<path d="M-24,0 L-22,-205 L0,-240 L24,-205 L24,0 Z" fill="#8a5a3b"/>'
        '<path d="M-10,-170 L-8,-60" fill="none" stroke-width="5" opacity="0.5"/></g>')

ROPE = 'stroke-linecap="round" fill="none"'


def _rope(d, w=9):
    return (f'<path d="{d}" stroke="#1b1b1b" stroke-width="{w + 8}" {ROPE}/>'
            f'<path d="{d}" stroke="#e2c98f" stroke-width="{w}" {ROPE}/>')


def _bg(sky="#a9cfd0", hill="#8fb27a", ground="#c98b4f", sun=(820, 420)):
    tufts = "".join(f'<path d="M{x},{y} l14,-38 l10,33 l14,-30 l9,34" fill="none" stroke="#1b1b1b" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"/>'
                    for x, y in ((60, 1720), (330, 1840), (760, 1700), (980, 1860), (520, 1960), (-120, 1880)))
    return (f'<rect x="-600" y="-900" width="2300" height="2260" fill="{sky}"/>'
            f'<circle cx="{sun[0]}" cy="{sun[1]}" r="120" fill="#f4c543" {INK}/>'
            f'<path d="M-600,1340 Q150,1060 450,1245 Q720,1110 1700,1290 L1700,1400 L-600,1400 Z" fill="{hill}" {INK}/>'
            f'<g {INK}><path d="M955,1270 L960,1150" fill="none" stroke-width="16"/>'
            f'<circle cx="958" cy="1110" r="70" fill="#6f9a62"/></g>'
            f'<rect x="-600" y="1340" width="2300" height="1400" fill="{ground}"/>'
            f'<path d="M-600,1340 L1700,1340" {INK}/>{tufts}')


DAY = _bg()
PAST = _bg(sky="#ead6a6", hill="#b9b07a", ground="#c9a06a", sun=(260, 380))
EVENING = _bg(sky="#f0b98a", sun=(880, 900))

# adult at x=600 y=1560 s=1.15 -> ankle (439, 1514); post at (170, 1590), tie at (170, 1430)
TIE = _rope("M439,1514 Q300,1500 170,1430")
# baby at x=560 y=1560 s=0.5 -> ankle (490, 1540); post at (300, 1590), tie (300, 1430)
BABY_SLACK = _rope("M490,1540 Q400,1560 300,1430", 7)
BABY_TAUT = _rope("M500,1535 L300,1430", 7)

ADULT = {"use": "elephant", "x": 600, "y": 1560, "s": 1.15}
POST_A = {"use": "post", "x": 170, "y": 1590, "s": 1.0}
BABY = {"use": "elephant", "x": 560, "y": 1560, "s": 0.5}
POST_B = {"use": "post", "x": 300, "y": 1590, "s": 1.0}
TEAR = '<path d="M705,1410 q-10,22 0,30 q10,-8 0,-30 Z" fill="#a9cfd0" stroke="#1b1b1b" stroke-width="4"/>'
SNAP = ('<path d="M305,1400 l14,40 l40,-18 l-22,38 l42,14 l-42,14 l22,38 l-40,-18 l-14,40 l-14,-40 '
        'l-40,18 l22,-38 l-42,-14 l42,-14 l-22,-38 l40,18 Z" fill="#d9483b" stroke="#1b1b1b" stroke-width="6"/>')

CARTOONS = [{
    "title": "The elephant and the thin rope",
    "story": "parable: a thin rope holds a grown elephant because it gave up pulling as a baby",
    "question": "What's one rope you finally broke?",
    "moral": "Some of the ropes holding you are just old beliefs.",
    "palette": {"ink": "#1b1b1b", "paper": "#f3e9d2", "sky": "#a9cfd0", "grass": "#8fb27a",
                "earth": "#c98b4f", "grey": "#8e9aa6", "accent red": "#d9483b", "accent yellow": "#f4c543"},
    "defs": {"elephant": ELEPHANT, "post": POST,
             "ropeL": _rope("M0,0 L-135,-42"), "ropeR": _rope("M0,0 L134,42")},
    "shots": [
        {"say": "A thin rope was holding a full grown elephant.", "bg": DAY, "items": [POST_A, ADULT],
         "fg": TIE, "camera": [[430, 1500, 3.0], [430, 1500, 2.6]]},
        {"say": "One pull, and it would snap.", "bg": DAY, "items": [POST_A, ADULT], "fg": TIE,
         "camera": [[420, 1460, 1.7], [540, 1260, 1.0]]},
        {"say": "So why does it stay?", "bg": DAY, "items": [POST_A, ADULT], "fg": TIE,
         "camera": [[870, 1200, 2.4], [870, 1200, 2.8]]},
        {"say": "Years ago, when it was small, it was tied to this post.", "bg": PAST,
         "items": [POST_B, BABY], "fg": BABY_SLACK, "camera": [[540, 1330, 1.25], [470, 1460, 1.7]]},
        {"say": "It pulled and pulled, for days.", "bg": PAST,
         "items": [POST_B, dict(BABY, r=-6, to={"r": -12}, shake=4)], "fg": BABY_TAUT,
         "camera": [[440, 1450, 1.8], [440, 1450, 2.0]]},
        {"say": "The rope never broke. So it stopped trying.", "bg": PAST, "items": [POST_B, BABY],
         "fg": BABY_SLACK + TEAR, "camera": [[690, 1410, 3.0], [690, 1410, 3.4]]},
        {"say": "Now it is huge. One pull would snap that rope.", "bg": DAY,
         "items": [POST_A, ADULT], "fg": TIE, "camera": [[540, 1250, 1.0], [600, 1360, 1.25]]},
        {"say": "It never pulls.", "bg": DAY, "items": [POST_A, ADULT], "fg": TIE,
         "camera": [[880, 1190, 3.4], [880, 1190, 3.8]]},
        {"say": "Some of the ropes holding you are just old beliefs.", "bg": DAY,
         "items": [POST_A, ADULT,
                   {"use": "ropeL", "x": 305, "y": 1472, "to": {"x": 250, "y": 1490, "r": -18}},
                   {"use": "ropeR", "x": 305, "y": 1472, "to": {"x": 360, "y": 1495, "r": 22}}],
         "fg": SNAP, "camera": [[305, 1470, 2.4], [305, 1470, 2.0]]},
        {"say": "Test them again.", "bg": EVENING,
         "items": [POST_A, dict(ADULT, to={"x": 830}, bob=10)], "fg": _rope("M170,1430 Q200,1480 240,1470"),
         "camera": [[600, 1300, 1.1], [760, 1300, 1.1]]},
        {"say": "What's one rope you finally broke? Tell me in the comments.", "bg": EVENING,
         "items": [POST_A, dict(ADULT, x=740, s=0.85, to={"x": 860}, bob=8)],
         "fg": _rope("M170,1430 Q200,1480 240,1470"), "camera": [[540, 1150, 0.95], [560, 1150, 1.0]]},
    ],
}]
