# -*- coding: utf-8 -*-
"""Builds the Russian versions of the main site pages under /ru/.

The English pages (index, tours, services, workshops, reviews, contact) stay
the single source of truth: every translatable element carries data-en /
data-ru (data-*-placeholder, data-*-href). This script resolves the Russian
strings into real static text, so each Russian page is fully indexable at
its own URL, and links the two versions with canonical + hreflang.

Run after editing any of the English pages:
    python tools/i18n/ru_pages.py

It also (idempotently) prepares the English pages: data-fixed-lang on <body>
and hreflang links in <head>.
"""
import os, re, sys
from html import escape, unescape
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from alt_ru import ALT_RU

SCR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(SCR, "..", ".."))
SITE = "https://yourguideuz.com"

# English path -> Russian path, for every page that has a Russian version.
RU_PATH = {
    "/": "/ru",
    "/tours": "/ru/tours",
    "/services": "/ru/services",
    "/workshops": "/ru/workshops",
    "/reviews": "/ru/reviews",
    "/contact": "/ru/contact",
    "/travel-guide": "/ru/travel-guide",
    "/travel-guide/why-visit-uzbekistan": "/ru/travel-guide/pochemu-stoit-posetit-uzbekistan",
    "/travel-guide/seven-lakes-tajikistan": "/ru/travel-guide/sem-ozer-tadzhikistana",
}

PAGES = {
    # file: (english path, russian file, title, description, og_title, og_description)
    "index.html": ("/", "ru/index.html",
        "YourGuideUz — индивидуальные и групповые туры по Узбекистану",
        "Авторские туры по Самарканду, Бухаре, Хиве, Ташкенту и пустыне Нурата с местными гидами. Небольшие группы, индивидуальные маршруты, поддержка 24/7.",
        "YourGuideUz — откройте Узбекистан",
        "Авторские туры по Великому шёлковому пути с местными гидами."),
    "tours.html": ("/tours", "ru/tours.html",
        "Туры — YourGuideUz | Туры по Узбекистану",
        "Индивидуальные и групповые туры по Самарканду, Бухаре, Хиве, Ташкенту и пустыне Нурата: от однодневных поездок до 8-дневных путешествий по Шёлковому пути.",
        None, None),
    "services.html": ("/services", "ru/services.html",
        "Услуги — YourGuideUz | Трансферы, бронирование и мероприятия",
        "Трансферы, бронирование отелей и ресторанов, встреча в аэропорту, организация свадеб и предложений руки и сердца, корпоративные мероприятия по всему Узбекистану.",
        None, None),
    "workshops.html": ("/workshops", "ru/workshops.html",
        "Мастер-классы — YourGuideUz | Ремёсла с местными мастерами",
        "Мастер-классы в Узбекистане: приготовление плова, вышивка сюзане, изготовление шёлковой бумаги, керамика, миниатюрная живопись и выпечка лепёшек в тандыре.",
        None, None),
    "reviews.html": ("/reviews", "ru/reviews.html",
        "Отзывы — YourGuideUz | Что говорят наши гости",
        "Отзывы путешественников об индивидуальных и групповых турах по Узбекистану с YourGuideUz.",
        None, None),
    "contact.html": ("/contact", "ru/contact.html",
        "Контакты — YourGuideUz | Спланируйте поездку в Узбекистан",
        "Свяжитесь с YourGuideUz, чтобы спланировать тур по Узбекистану: WhatsApp, Telegram, телефон и e-mail — обычно отвечаем в течение дня.",
        None, None),
}

def read(p):
    return open(p, encoding="utf-8", newline="").read()

def write(p, s, crlf):
    s = s.replace("\r\n", "\n")
    if crlf:
        s = s.replace("\n", "\r\n")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8", newline="").write(s)

def abs_url(path):
    return SITE + ("/" if path == "/" else path)

# ------------------------------------------------------------------ links
HREF = re.compile(r'<a\b[^>]*>')

def localize_links(s):
    """Point root-relative links of pages that have a Russian version to it.
    Language-switch links (with hreflang) are left alone."""
    def tag(m):
        t = m.group(0)
        if "hreflang=" in t:
            return t
        def href(h):
            url = h.group(1)
            path, sep, rest = re.match(r"([^#?]*)([#?]?)(.*)", url).groups()
            if path in RU_PATH:
                return f'href="{RU_PATH[path]}{sep}{rest}"'
            return h.group(0)
        return re.sub(r'(?<![\w-])href="(/[^"]*)"', href, t)
    return HREF.sub(tag, s)

# ------------------------------------------------------------------ text
LEAF = re.compile(r'<(?P<tag>[a-zA-Z][a-zA-Z0-9]*)(?P<attrs>\s[^<>]*?)>(?P<body>[^<]*)</(?P=tag)>')

def attr(attrs, name):
    m = re.search(r'(?<![\w-])' + re.escape(name) + r'="([^"]*)"', attrs)
    return m.group(1) if m else None

def to_russian_text(s):
    def leaf(m):
        ru = attr(m.group("attrs"), "data-ru")
        if ru is None:
            return m.group(0)
        return f'<{m.group("tag")}{m.group("attrs")}>{escape(unescape(ru), quote=False)}</{m.group("tag")}>'
    s = LEAF.sub(leaf, s)
    def ph(m):
        t = m.group(0); ru = attr(t, "data-ru-placeholder")
        return re.sub(r'(?<![\w-])placeholder="[^"]*"', f'placeholder="{ru}"', t) if ru is not None else t
    s = re.sub(r"<(?:input|textarea)\b[^>]*data-ru-placeholder=[^>]*>", ph, s)
    def hr(m):
        t = m.group(0); ru = attr(t, "data-ru-href")
        return re.sub(r'(?<![\w-])href="[^"]*"', f'href="{ru}"', t, count=1) if ru is not None else t
    s = re.sub(r"<a\b[^>]*data-ru-href=[^>]*>", hr, s)
    return s

MISSING_ALT = set()

def translate_alts(s):
    def alt(m):
        en = unescape(m.group(1))
        if en in ALT_RU:
            return f' alt="{escape(ALT_RU[en])}"'
        if en.strip():
            MISSING_ALT.add(en)
        return m.group(0)
    return re.sub(r' alt="([^"]*)"', alt, s)

def absolutize(s):
    s = re.sub(r'(?<![\w-])(src|href)="(?:\./)?(images|assets)/', r'\1="/\2/', s)
    s = re.sub(r'(?<![\w-])srcset="([^"]*)"',
               lambda m: 'srcset="' + re.sub(r'(^|,\s*)(?:\./)?(images|assets)/', r'\1/\2/', m.group(1)) + '"', s)
    return s

# ------------------------------------------------------------------ head
def hreflang_block(en_path):
    en, ru = abs_url(en_path), abs_url(RU_PATH[en_path])
    return (f'<link rel="alternate" hreflang="en" href="{en}">\n'
            f'<link rel="alternate" hreflang="ru" href="{ru}">\n'
            f'<link rel="alternate" hreflang="x-default" href="{en}">\n')

def prepare_english(s, en_path):
    s = s.replace("\r\n", "\n")
    if "data-fixed-lang" not in s:
        s = re.sub(r"<body ([^>]*?)class=", r"<body \1data-fixed-lang class=", s, count=1)
        assert "data-fixed-lang" in s
    if 'hreflang="ru"' not in s:
        canon = f'<link rel="canonical" href="{abs_url(en_path)}">\n'
        assert canon in s, en_path
        s = s.replace(canon, canon + hreflang_block(en_path), 1)
    return s

def build_russian(en_src, en_path, title, desc, og_title, og_desc):
    s = en_src
    s = to_russian_text(s)
    s = translate_alts(s)
    s = absolutize(s)
    s = localize_links(s)
    s = s.replace('<html lang="en">', '<html lang="ru">', 1)
    s = re.sub(r"<title>.*?</title>", f"<title>{escape(title, quote=False)}</title>", s, count=1, flags=re.S)
    s = re.sub(r'(<meta name="description" content=")[^"]*(")', lambda m: m.group(1) + escape(desc) + m.group(2), s, count=1)
    if og_title:
        s = re.sub(r'(<meta property="og:title" content=")[^"]*(")', lambda m: m.group(1) + escape(og_title) + m.group(2), s, count=1)
    if og_desc:
        s = re.sub(r'(<meta property="og:description" content=")[^"]*(")', lambda m: m.group(1) + escape(og_desc) + m.group(2), s, count=1)
    s = s.replace(f'<link rel="canonical" href="{abs_url(en_path)}">',
                  f'<link rel="canonical" href="{abs_url(RU_PATH[en_path])}">', 1)
    # header language buttons: Russian is the active one
    s = s.replace('data-lang="en" class="active"', 'data-lang="en"')
    s = re.sub(r'data-lang="ru">', 'data-lang="ru" class="active">', s)
    return s

def main():
    for fname, (en_path, ru_file, title, desc, og_t, og_d) in PAGES.items():
        p = os.path.join(ROOT, fname)
        raw = read(p)
        crlf = "\r\n" in raw
        en = prepare_english(raw, en_path)
        write(p, en, crlf)
        ru = build_russian(en, en_path, title, desc, og_t, og_d)
        write(os.path.join(ROOT, ru_file), ru, False)
        print("ok", fname, "->", ru_file)
    if MISSING_ALT:
        print("WARNING: no Russian alt text for:")
        for a in sorted(MISSING_ALT): print("   ", a)

if __name__ == "__main__":
    main()
