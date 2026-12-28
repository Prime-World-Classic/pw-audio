# -*- coding: utf-8 -*-
"""Добавляет в FMOD-проект звуки Суккуба (группа SFX, папка /SFX3/): по одному wav на событие, без разброса высоты.
wav: SFXNew/succubus_*.wav, генератор - .claude/pw-tools/audio/make_succubus_game.py.
Патчит PrimeWorldtest.fdp и PrimeWorld.fdp (копия *.fdp.before_succubus), повторный запуск ничего не меняет.
Затем: fmod_designercl -pc -S SFX PrimeWorldtest.fdp и скопировать PrimeWorld.fev + SFX.fsb в Data\\Audio.
"""
import os, re, shutil, uuid
import xml.dom.minidom

HERE = os.path.dirname(os.path.abspath(__file__))
ONE, LOOP = "Laguna_DolphinDive", "Laguna_SharkApproach"  # образцы: разовый звук и петля
#          событие               wav           образец fadeout, мс  сразу звучит
EVENTS = [("Succubus_HeartGo", "heart_go", ONE, 200, 4), ("Succubus_HeartLoop", "heart_loop", LOOP, 200, 4), ("Succubus_HeartHit", "heart_hit", ONE, 200, 4),
          ("Succubus_Wave", "wave", ONE, 200, 4), ("Succubus_Ascend", "ascend", ONE, 300, 4), ("Succubus_Meteor", "meteor", ONE, 60, 4), ("Succubus_MeteorHit", "meteor_hit", ONE, 200, 4),
          ("Succubus_Ring", "ring", ONE, 250, 4), ("Succubus_RingBlast", "ring_blast", ONE, 200, 4), ("Succubus_Spiral", "spiral", ONE, 120, 4), ("Succubus_Land", "land", ONE, 200, 4),
          ("Succubus_Blink", "blink", ONE, 200, 4), ("Succubus_Beat", "beat", ONE, 60, 10),
          ("Succubus_WhipIdle", "whip_idle", ONE, 150, 4), ("Succubus_StepChain", "step_chain1", ONE, 60, 4)]
# несколько wav в одном событии (случайный выбор) и свойства события поверх образца: цепь на шаге слышна как сам шаг (Heroes/Prince/Animation/Move)
MORE = {"Succubus_StepChain": ["step_chain2", "step_chain3"]}
PROPS = {"Succubus_StepChain": dict(volume_db=-15, mindistance=1, maxdistance=40, category="sound/Heroes", TEMPLATE_PROP_VOLUME=0, TEMPLATE_PROP_X_3D_MIN_DISTANCE=0, TEMPLATE_PROP_X_3D_MAX_DISTANCE=0)}


def new_guids(block):
    return re.sub(r"<guid>\{[0-9a-fA-F-]{36}\}</guid>", lambda m: "<guid>{%s}</guid>" % uuid.uuid4(), block)


def find(text, pattern):
    m = re.search(pattern, text, re.S)
    if not m:
        raise SystemExit("block not found: " + pattern[:90])
    return m


def put(e, tag, val):
    e, k = re.subn(r"<%s>[^<]*</%s>" % (tag, tag), "<%s>%s</%s>" % (tag, val, tag), e)
    assert k == 1, (tag, k)
    return e


def patch(path):
    with open(path, "rb") as f:
        text = f.read().decode("utf-8")
    nl = "\r\n" if "\r\n" in text else "\n"
    done = []
    for name, wav, src, fade, plays in EVENTS:
        if "<name>%s</name>" % name in text:
            continue
        sd = find(text, r"<sounddef>\s*<name>/SFX3/%s</name>.*?</sounddef>" % src)
        ev = find(text, r"<event>\s*<name>%s</name>.*?</event>" % src)
        wf = find(text, r"<waveform>\s*<filename>[^<]*%s\.wav</filename>\s*<guid>.*?</waveform>" % src)
        w = lambda s: re.sub(r"<filename>[^<]*</filename>", "<filename>sfxnew/succubus_%s.wav</filename>" % wav, s)
        s = new_guids(w(sd.group(0).replace(src, name)))
        assert s.count("<filename>") == 1
        e = new_guids(ev.group(0).replace(src, name))
        for t, v in (("fadeout_time", fade), ("pitch_randomization", 0), ("volume_randomization", 0), ("maxplaybacks", plays), ("TEMPLATE_PROP_PITCH_RANDOMIZATION", 0)):
            e = put(e, t, v)
        for t, v in PROPS.get(name, {}).items():
            e = put(e, t, v)
        wfs = [w(wf.group(0))]
        for extra in MORE.get(name, []):
            sub = lambda x: x.replace("succubus_%s.wav" % wav, "succubus_%s.wav" % extra)
            one = re.search(r"<waveform>.*?</waveform>", s, re.S).group(0)
            s = s.replace("</sounddef>", sub(one) + nl + "</sounddef>")
            wfs.append(sub(wfs[0]))
        for m, b in sorted(((sd, s), (ev, e), (wf, nl.join(new_guids(x) for x in wfs))), key=lambda x: -x[0].end()):
            text = text[:m.end()] + nl + b + text[m.end():]
        done.append(name)
    if not done:
        print("already patched:", os.path.basename(path)); return
    xml.dom.minidom.parseString(text.encode("utf-8"))  # проверка, что XML цел
    if not os.path.exists(path + ".before_succubus"):
        shutil.copyfile(path, path + ".before_succubus")
    with open(path, "wb") as f:
        f.write(text.encode("utf-8"))
    print("patched:", os.path.basename(path), len(done))


for wav in [e[1] for e in EVENTS] + sum(MORE.values(), []):
    if not os.path.exists(os.path.join(HERE, "SFXNew", "succubus_%s.wav" % wav)):
        raise SystemExit("SFXNew\\succubus_%s.wav not found" % wav)
for p in ("PrimeWorldtest.fdp", "PrimeWorld.fdp"):
    patch(os.path.join(HERE, p))
