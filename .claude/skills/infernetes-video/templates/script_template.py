"""Topic script template: copy to outputs/inferenetes-videos/<slug>/src/script.py and replace the example content.

Engine contract (see scripts/engine.py):
  * Scene(chapter, title, lines=[captions], draw=fn, say=[spoken forms], terms=[(term, definition, line_idx)])
  * draw(d, t, s): d = house_style.Draw, t = seconds into the scene, s.at(i) = when caption i starts, s.k = current caption
    -> make visuals appear exactly when narrated:  a = ramp(t, s.at(2))   |   glow while spoken: hi = win(t, s.at(1), s.end(1))
  * Content is drawn in 1920x1080 space (Shorts: 1080x1920). Keep content inside y 170..880 so header and captions stay clear
    (Shorts: y 420..1450).
  * Never fade the first frame; the engine prepends the 3.0 s starting banner (MAIN.opening) and the Short hook card.
  * Opening order is mandatory: 3.0 s title banner, Problem Statement scene, quick presenter intro, then numbered topic flow.
  * Ending is mandatory: MAIN.sources is never empty; the engine appends the Sources & References slide as the last scene.
  * Leave 0.8 s or more between major steps and 1.2 s or more between chapters. A main video must be <= 900 seconds; split it into numbered parts if needed.

This example is a tiny 3-chapter explainer ("What happens when you type a URL") that exercises every helper.
Render it:  python .claude/skills/infernetes-video/scripts/engine.py outputs/inferenetes-videos/<slug>/src/script.py all --preview 40
"""
from engine import *   # noqa: F401,F403  Scene, Video, Seq, M, N, ramp, win, palette, emoji ...

SLUG = "dns-in-plain-english"          # must equal the outputs/inferenetes-videos/<slug>/ folder name
SERIES = "NETWORKING · DNS"
CHAPTERS = ["Problem Statement", "Presenter", "The hook", "Vocabulary", "The lookup, step by step"]


# ---------------------------------------------------------------- draw functions (one per visual beat)
def hook_visual(d, t, s):
    """running example: the browser bar, then the 'phone book' analogy"""
    a = ramp(t, 0.0, 0.5)
    d.card(360, 260, 1200, 150, "YOUR BROWSER", CYAN, a, hi=win(t, s.at(0), s.end(0)))
    d.mono("https://shop.contoso.com", 410, 362, 40, WHITE, a)
    b = ramp(t, s.at(1))
    d.arrow(960, 430, 960, 540, MUTED, b, prog=b)
    d.box(960, 620, 520, 120, "93.184.216.34", AMBER, b, hi=win(t, s.at(1), s.end(2)), size=36, sub="what the network actually needs")

def vocab_cards(d, t, s):
    cards = [("1f310", "Domain name", "the name people type", CYAN),      # Noto emoji codepoints
             ("1f522", "IP address", "the number machines route to", AMBER),
             ("1f4d2", "DNS resolver", "the phone-book librarian", VIOLET)]
    for i, (emo, name, role, col) in enumerate(cards):
        x0 = 170 + i * 540; a = ramp(t, s.at(i)); hi = win(t, s.at(i), s.end(i))
        d.card(x0, 300, 480, 300, None, col, a, hi)
        emoji(d.x, emo, x0 + 85, 420, 72, a)
        d.text(name, x0 + 150, 410, 38, col, a)
        d.text(role, x0 + 150, 460, 26, MUTED, a, bold=False)

SEQ = Seq([("b", 330, "Browser", CYAN), ("r", 960, "Resolver", VIOLET), ("n", 1590, "contoso.com DNS", AMBER)], top=220, bottom=860)

def lookup_seq(d, t, s):
    items = SEQ.layout([
        M("b", "r", "shop.contoso.com ?", s.at(0), col=CYAN, n=1),
        M("r", "n", "A record for shop?", s.at(1), col=VIOLET, n=2),
        M("n", "r", "93.184.216.34  TTL 300", s.at(2), col=AMBER, n=3, resp=True),
        M("r", "b", "93.184.216.34", s.at(3), col=GREEN, n=4, resp=True),
        N("r", ["cached for 300 s"], s.at(3) + 0.6, col=GREEN),
    ], y0=330)
    SEQ.heads(d, ramp(t, 0.0), hi={"b": win(t, s.at(0), s.end(0)), "r": win(t, s.at(1), s.end(3)), "n": win(t, s.at(2), s.end(2))})
    SEQ.draw(d, t, items)

def record_card(d, t, s):
    """real artefact highlighted line by line"""
    a = ramp(t, 0.0)
    d.card(300, 260, 1320, 360, "DNS ZONE · CONTOSO.COM", AMBER, a)
    lines = [[("shop", CYAN), ("   300  IN  ", MUTED), ("A", VIOLET), ("      93.184.216.34", AMBER)],
             [("www ", CYAN), ("   300  IN  ", MUTED), ("CNAME", VIOLET), ("  shop.contoso.com.", WHITE)]]
    d.code(lines, 350, 400, 34, a, hl={min(s.k, 1)}, hlw=1200)


# ---------------------------------------------------------------- the main video
OPENING = dict(kicker="DNS · EXPLAINED SIMPLY", line1="What happens when",
               line2=[("you type a ", WHITE), ("URL", CYAN)],
               subtitle="The internet's phone book, step by step",
               row=[("Name", CYAN), ("Resolver", VIOLET), ("IP", AMBER)],
               side=[("shop.contoso", CYAN, False), ("93.184.216.34", AMBER, False), ("TTL 300", VIOLET, False)],
               footer="Domains · Resolvers · Records · ", footer_hi="in plain English")

def problem_visual(d, t, s):
    """Problem Statement: build curiosity. Relatable moment -> stakes -> curiosity gap -> open question. No solution yet."""
    d.card(280, 210, 1360, 600, "THE PROBLEM", AMBER, ramp(t, 0.0), hi=1)
    d.mono("curl https://shop.contoso.com", 960, 310, 34, CYAN, ramp(t, s.at(0)), align="c")
    d.mono("Could not resolve host", 960, 370, 34, AMBER, ramp(t, s.at(0)), align="c")
    d.text("Servers fine. Network fine. Shop unreachable.", 960, 460, 34, WHITE, ramp(t, s.at(1)), align="c")
    d.text("Computers route by number, people remember names.", 960, 540, 30, MUTED, ramp(t, s.at(2)), align="c")
    d.text("A tiny lookup you never see happens before every click.", 960, 600, 30, MUTED, ramp(t, s.at(3)), align="c")
    d.text("So how does a name become a route, in milliseconds?", 960, 700, 38, WHITE, ramp(t, s.at(4)), align="c")


def presenter_visual(d, t, s):
    """presenter intro: profile photo (contexts/profile/profile.jpg) + name; disclaimer line appears with its caption"""
    a = ramp(t, 0.0)
    d.card(330, 250, 1260, 440, "INFERNETES", CYAN, a, hi=1)
    photo(d.x, PROFILE_PHOTO, 560, 470, 260, a, ring=CYAN)
    d.text("Bibhu Mishra", 760, 440, 58, WHITE, ramp(t, s.at(0)))
    d.text("Cloud & AI architect", 760, 500, 32, CYAN, ramp(t, s.at(0)))
    d.text("Independent video · views are my own", 760, 580, 26, MUTED, ramp(t, s.at(2)), bold=False)


MAIN = Video(
    slug=SLUG, series=SERIES, chapters=CHAPTERS, opening=OPENING,
    sources=[("IETF", "RFC 1034 · Domain names, concepts and facilities", "rfc-editor.org/rfc/rfc1034")],
    scenes=[
        Scene(0, CHAPTERS[0], [
            "You type shop dot contoso dot com, press Enter, and get: could not resolve host.",
            "The servers are up. The network is fine. Yet every customer sees an error, and every minute costs sales.",
            "Here's the catch: computers route traffic by number, but people remember names.",
            "Before every click, a tiny lookup you never see has to work, and the old hand-kept list of names stopped scaling decades ago.",
            "So how does a name become a route, reliably and in milliseconds?",
        ], problem_visual),
        Scene(1, CHAPTERS[1], [                # intro + disclaimer from contexts/profile/profile.md
            "Welcome to Infernetes. I'm Bibhu, a cloud and AI architect.",
            "Let's break down DNS the hands-on way.",
            "Quick note: this is an independent video. The views here are my own, and I'm not representing any organization.",
        ], presenter_visual),
        Scene(2, CHAPTERS[2], [
            "In this video, you'll see exactly how that lookup works. You type shop.contoso.com and press Enter.",
            "But the network has no idea what that name means.",
            "It only understands numbers.",
        ], hook_visual, say=["In this video, you'll see exactly how that lookup works. You type shop dot contoso dot com and press Enter.", None, None]),
        Scene(3, CHAPTERS[3], [
            "A domain name is the human-friendly name you type.",
            "An IP address is the number the network actually routes to.",
            "A DNS resolver is the librarian that looks one up from the other.",
        ], vocab_cards, terms=[("Domain name", "The readable name of a website, like shop.contoso.com.", 0),
                               ("IP address", "The numeric address the network delivers packets to.", 1),
                               ("DNS resolver", "A server that turns names into IP addresses for you.", 2)]),
        Scene(4, CHAPTERS[4], [
            "One. Your browser asks the resolver for shop dot contoso dot com.",
            "Two. The resolver asks contoso's own DNS server.",
            "Three. That server answers with the address and how long to trust it.",
            "Four. The resolver hands the address back, and keeps a copy.",
        ], lookup_seq),
        Scene(4, CHAPTERS[4], [
            "Here is the record that made it happen: a single A record.",
            "And this CNAME line simply points www at the same place.",
        ], record_card, terms=[("A record", "A DNS entry mapping a name to an IPv4 address.", 0)]),
    ],
)
for sc in MAIN.scenes:                     # `say` entries of None mean "speak the caption as written"
    if sc.say: sc.say = [x if x else sc.lines[i] for i, x in enumerate(sc.say)]


# ---------------------------------------------------------------- Shorts (9:16)
def short_visual(d, t, s):
    a = ramp(t, 0.0)
    d.box(540, 700, 760, 150, "shop.contoso.com", CYAN, a, hi=win(t, s.at(0), s.end(0)), size=44)
    b = ramp(t, s.at(1)); d.arrow(540, 790, 540, 960, MUTED, b, prog=b)
    d.box(540, 1060, 760, 150, "93.184.216.34", AMBER, b, hi=win(t, s.at(1), s.end(2)), size=44)

SHORTS = [
    Video(slug=SLUG, series=SERIES, chapters=["DNS"], vertical=True,
          hook=dict(kicker="DNS IN 45 SECONDS", title="Your browser can't read web addresses",
                    draw=lambda d: (d.box(540, 900, 760, 150, "shop.contoso.com", CYAN, 1, hi=1, size=44),
                                    d.text("?", 540, 1140, 120, AMBER, 1, align='c'))),   # key visual on frame 0
          scenes=[Scene(0, "The phone book of the internet", [
              "Your browser can't actually use the name you type.",
              "It needs a number, an IP address.",
              "A DNS resolver looks that number up, like a phone book.",
          ], short_visual)]),
]

# ---------------------------------------------------------------- thumbnails A (= OPENING), B, C
THUMBS = [
    OPENING,
    dict(OPENING, line1="Your browser", line2=[("can't read ", WHITE), ("names", CYAN)]),
    dict(OPENING, line1="DNS in", line2=[("four ", WHITE), ("steps", CYAN)]),
]
SOURCES = MAIN.sources
