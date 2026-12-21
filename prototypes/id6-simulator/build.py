"""Embed current RHMI titles, gauge definitions and sample DME descriptions."""
import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET

here = Path(__file__).resolve().parent
source = here.parents[1] / 'source'
common = source / 'native/src/common'
def catalog(name):
    return json.loads((source / 'localization' / name).read_text(encoding='utf8'))

zh = catalog('zh-CN.json')
dme = catalog('dme-zh-CN.json')
titles = []
for app in ('SportDeck','BoostDeck','WarmDeck','ShiftDeck','LaunchDeck','DeckAppearance'):
    xml = ET.parse(source / 'native/manifests' / (app+'.xml'))
    titles.append(zh[xml.find('pluginApp').attrib['text']])
titles.insert(5, '发动机故障码')
signals = []
for line in (common/'boost_signals.def').read_text().splitlines():
    if line.startswith('SIGNAL('):
        name = line.split('"')[1]
        signals.append(zh[name])
assert len(signals)==32
codes = [[code,dme[desc]] for code,desc in re.findall(r'0x(\w+), "([^"]+)"',(common/'dme_descriptions.h').read_text()) if code in ('118001','120308','140110')]
assert len(codes)==3
data = json.dumps(dict(titles=titles,signals=signals,codes=codes),ensure_ascii=False).replace('<',r'\u003c')
template = (here/'template.html').read_text(encoding='utf8')
assert template.count('/*RESOURCE*/null')==1
(here/'iDriveDeck-Simulator.html').write_text(template.replace('/*RESOURCE*/null',data),encoding='utf8')
