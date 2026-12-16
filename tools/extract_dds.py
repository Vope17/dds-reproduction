"""Extract personal DDS slides and prune unrelated package parts (stdlib only).

python extract_dds.py GROUP.pptx PERSONAL.pptx
Uses titles and content, rather than physical slide numbers.
"""
from copy import deepcopy
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from xml.etree import ElementTree as E
import posixpath as posix
import sys

P='http://schemas.openxmlformats.org/presentationml/2006/main'
A='http://schemas.openxmlformats.org/drawingml/2006/main'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
REL='http://schemas.openxmlformats.org/package/2006/relationships'
NS={'p':P,'a':A}
for prefix,uri in [('p',P),('a',A),('r',R)]:E.register_namespace(prefix,uri)
def xml(r):return E.tostring(r,encoding='utf-8',xml_declaration=True)
def strings(r):return [''.join(p.itertext()) for p in r.findall('.//a:t',NS)]
def target(base,t):return t.lstrip('/') if t.startswith('/') else posix.normpath(posix.join(posix.dirname(base),t))
def relpath(part):return posix.join(posix.dirname(part),'_rels',posix.basename(part)+'.rels')
def settext(shape,text):
    body=shape.find('p:txBody',NS);proto=deepcopy(body.find('a:p',NS))
    if proto is None:proto=E.Element(f'{{{A}}}p')
    if proto.find('a:r',NS) is None:
        run=E.SubElement(proto,f'{{{A}}}r');E.SubElement(run,f'{{{A}}}rPr',sz='1100');E.SubElement(run,f'{{{A}}}t')
    for p in body.findall('a:p',NS):body.remove(p)
    for line in text.split('\n'):
        p=deepcopy(proto);runs=p.findall('a:r',NS)
        runs[0].find('a:t',NS).text=line
        for run in runs[1:]:p.remove(run)
        end=p.find('a:endParaRPr',NS)
        if end is not None:p.remove(end);p.append(end)
        body.append(p)
def shape(root,ident):
    candidates=root.findall('p:cSld/p:spTree/p:sp',NS)
    if ident=='2':return next(s for s in candidates if any(t.startswith(('B. Related','References')) for t in strings(s)))
    if ident=='26':return next(s for s in candidates if any(t.startswith('[9]') for t in strings(s)))
    if ident in ['5','30']:return next(s for s in candidates if s.find('p:txBody',NS) is not None and (not ''.join(strings(s)).strip() or ''.join(strings(s)).startswith('[9] AWStream：')))
    raise ValueError(ident)

def extract(source,output):
    with ZipFile(source) as z:files={n:z.read(n) for n in z.namelist()}
    pres=E.fromstring(files['ppt/presentation.xml']);rels=E.fromstring(files['ppt/_rels/presentation.xml.rels'])
    ids=pres.find('p:sldIdLst',NS);byrid={r.get('Id'):r for r in rels}
    slides=[]
    for logical,e in enumerate(ids,1):
        path=target('ppt/presentation.xml',byrid[e.get(f'{{{R}}}id')].get('Target'))
        rt=E.fromstring(files[path]);text=' '.join(strings(rt))
        slides.append((logical,e,path,rt,text))
    def find(predicate):
        matches=[s for s in slides if predicate(s[4])]
        assert len(matches)==1,[(s[0],s[4][:60]) for s in matches]
        return matches[0]
    selected=[find(lambda t:t.startswith('Paper 3') and 'Overview' in t),
              find(lambda t:t.startswith('Paper 3') and 'Experiments' in t),
              find(lambda t:t.startswith('B. Related Works')),
              find(lambda t:'References (2/2)' in t),
              find(lambda t:t.startswith('Paper 3 · Evidence') and 'Venue' in t),
              find(lambda t:t.startswith('Paper 3 · Evidence') and 'Quality' in t)]
    # Related Works: preserve only this member's two rows.
    _,_,path,rt,_=selected[2]
    table=rt.find('.//a:tbl',NS);rows=table.findall('a:tr',NS)
    for row in rows[1:]:
        if not any(x in ' '.join(strings(row)) for x in ['AWStream','TileClipper']):table.remove(row)
    assert len(table.findall('a:tr',NS))==3
    for row,h in zip(table.findall('a:tr',NS),[.5,1.7,1.7]):
        row.set('h',str(round(h*914400)))
        for pr in row.findall('.//a:rPr',NS):pr.set('sz','1300')
    frame=rt.find('p:cSld/p:spTree/p:graphicFrame',NS)
    frame.find('p:xfrm/a:ext',NS).set('cy',str(round(3.9*914400)))
    settext(shape(rt,'2'),'DDS · Related Works 相關研究')
    for i,row in enumerate(table.findall('a:tr',NS)[1:],1):row.find('a:tc/a:txBody/a:p/a:r/a:t',NS).text=str(i)
    settext(shape(rt,'5'),'[9] AWStream：Abstract、Table 3；[13] TileClipper：Table 2、§4–5。\n各篇資料、指標及設定不同，不直接排名；TileClipper 比較用的 DDS 經作者修改。')
    footer=shape(rt,'5').find('p:spPr/a:xfrm',NS)
    footer.find('a:off',NS).set('y',str(round(6.5*914400)))
    footer.find('a:ext',NS).set('cy',str(round(.45*914400)))
    # References: include DDS itself, all citations on the extracted pages, and personal AI disclosure.
    ref1=find(lambda t:'References (1/2)' in t)[3]
    paragraphs=[' '.join(t.text or '' for t in p.findall('.//a:t',NS)) for p in ref1.findall('.//a:p',NS)]
    refs=[next(p for p in paragraphs if p.startswith(f'[{n}]')) for n in [7,8]]
    rr=selected[3][3]
    refs+=[' '.join(t.text or '' for t in p.findall('.//a:t',NS)) for p in shape(rr,'26').findall('p:txBody/a:p',NS)]
    settext(shape(rr,'2'),'DDS · References 參考文獻')
    settext(shape(rr,'26'),'\n'.join(refs))
    for pr in shape(rr,'26').findall('.//a:rPr',NS):pr.set('sz','1150')
    settext(shape(rr,'30'),'AI 使用：許智棟使用 Codex 協助理解、查證、流程重繪、圖表整理與排版。\n沿用全組引用編號；本檔為個人抽取版，復現尚未執行。')
    # Rebuild slide list and remove links to every unselected slide.
    keep_ids={s[1].get(f'{{{R}}}id') for s in selected}
    for e in list(ids):ids.remove(e)
    for i,(_,entry,path,rt,_) in enumerate(selected,1):
        ids.append(entry)
        for f in rt.findall('.//a:fld',NS):
            if f.get('type')=='slidenum':f.find('a:t',NS).text=str(i)
        files[path]=xml(rt)
        # Speaker notes contain only the selected slide's text and this member's context.
        sr=E.fromstring(files[relpath(path)])
        for rel in sr:
            if rel.get('Type').endswith('/notesSlide'):
                note=target(path,rel.get('Target'));nr=E.fromstring(files[note])
                sp=next(s for s in nr.findall('.//p:sp',NS) if s.find('p:txBody',NS)is not None)
                if i==3:settext(sp,'DDS 相關研究：AWStream [9] 與 TileClipper [13]。方法、資料與限制見資料包 evidence/DDS_RelatedWorks_查證.md。')
                elif i==4:settext(sp,'DDS 個人資料包引用，保留全組編號以便回查。所有實驗數據為論文結果，未完成本組復現。')
                files[note]=xml(nr)
    for rel in list(rels):
        if rel.get('Type').endswith('/slide') and rel.get('Id') not in keep_ids:rels.remove(rel)
    for tag in ['custShowLst','extLst']:
        for el in pres.findall(f'p:{tag}',NS):pres.remove(el)
    files['ppt/presentation.xml']=xml(pres);files['ppt/_rels/presentation.xml.rels']=xml(rels)
    # Fresh metadata, so the personal artifact does not retain the group's slide titles.
    EP='http://schemas.openxmlformats.org/officeDocument/2006/extended-properties'
    app=E.Element(f'{{{EP}}}Properties')
    for k,v in [('Application','DDS personal extraction'),('Slides','6'),('Notes','6')]:E.SubElement(app,f'{{{EP}}}{k}').text=v
    files['docProps/app.xml']=xml(app)
    core=E.fromstring(files['docProps/core.xml'])
    for el in core:
        if el.tag.endswith('}title'):el.text='DDS 個人簡報 · 奇異果／許智棟'
        elif el.tag.endswith('}creator'):el.text='許智棟'
        elif el.tag.endswith('}lastModifiedBy'):el.text='DDS personal extraction'
    files['docProps/core.xml']=xml(core)
    # Follow package relationships to retain only actually needed layouts, fonts, notes and media.
    reachable={'_rels/.rels'};queue=[]
    for rel in E.fromstring(files['_rels/.rels']):queue.append(rel.get('Target').lstrip('/'))
    while queue:
        part=queue.pop()
        if part in reachable:continue
        assert part in files,part
        reachable.add(part);rp=relpath(part)
        if rp in files:
            reachable.add(rp)
            for rel in E.fromstring(files[rp]):
                if rel.get('TargetMode')!='External':queue.append(target(part,rel.get('Target')))
    types=E.fromstring(files['[Content_Types].xml'])
    for el in list(types):
        if el.tag.endswith('}Override') and el.get('PartName').lstrip('/') not in reachable:types.remove(el)
    files['[Content_Types].xml']=xml(types);reachable.add('[Content_Types].xml')
    assert sum(n.startswith('ppt/slides/slide') and n.endswith('.xml') for n in reachable)==6
    with ZipFile(output,'w',ZIP_DEFLATED) as z:
        for name in sorted(reachable):z.writestr(name,files[name])
    return [{'source_page':s[0],'source_part':s[2]} for s in selected]

if __name__=='__main__':print(extract(*map(Path,sys.argv[1:3])))
