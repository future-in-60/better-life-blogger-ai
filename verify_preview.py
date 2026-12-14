"""Validate the delivered artifact as a reader receives it, including local images."""
import hashlib
import json
import re
from pathlib import Path

from bs4 import BeautifulSoup
from PIL import Image

from photos import canonical_license, trusted_https
from quality import audit
from research import allowed, sufficient
from source_first import institution


def verify(root):
    def read(name):
        return json.loads((root / (name + '.json')).read_text())

    def require(condition, message):
        if not condition:
            raise ValueError(message)

    delivery = read('delivery')
    staged=delivery.get('pending_inspect') is True
    require(delivery['status']==('HOLD' if staged else 'PREVIEW READY') and
            delivery['blogger_write_attempted'] is False,'Preview only')
    if staged:
        require((root/'claim-audit.json').exists() and read('selection')['automatic'],
                'Missing independent mapping')
        require(read('write')['status']=='READY FOR REVIEW' and not read('write')['blockers'],
                'Uncleared draft')
        require(read('review')['status']=='READY FOR REVIEW' and not read('review').get('rejected'),
                'Unapproved review')
    soup = BeautifulSoup((root / 'article.html').read_text(), 'html.parser')
    require(soup.html['lang']=='en' and soup.title.string == soup.h1.get_text() == delivery['title'], 'Title or language mismatch')
    require(soup.select_one('meta[name=description]')['content'] == delivery['description'], 'Missing description')
    article = soup.article
    images = article.select('figure img')
    records = read('photo-diagnostics')
    require(records['visual_review_enabled'] and len(images)==len(records['photos'])==3, 'Expected three reviewed photos')
    hashes = set()
    for photo in records['photos']:
        name = photo['src']
        require(re.fullmatch('[a-f0-9]{24}\\.webp', name), 'Unsafe filename')
        path = root / name
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if staged:
            require(photo.get('sha256')==digest and str(photo.get('author') or '').strip(),
                    'Missing author or inconsistent file hash')
        require(digest[:24] == name[:24] and digest not in hashes, 'Photo checksum or duplicate')
        hashes.add(digest)
        with Image.open(path) as image:
            require(image.format=='WEBP', 'Unexpected image format')
            image.verify()
        img = article.find('img', src=name)
        require(img and img.get('alt'), 'Missing accessible image')
        links = {a.get('href') for a in img.parent.select('figcaption a')}
        require(photo['license'] in links and canonical_license(photo['license']) == photo['license'], 'Invalid license')
        require(photo['source'] in links and trusted_https(photo['source'],'commons.wikimedia.org'), 'Invalid attribution link')
        require((photo['attribution'] or photo['author']) in img.parent.get_text(), 'Missing author')
    for tag in article.select('figure, h1'):
        tag.decompose()
    cited = read('write')['evidence_log']
    verified = read('evidence-checked')
    if staged and (root/'run-info.json').exists() and read('run-info')['version'].startswith(('8.9.','8.10.','8.11.','8.12.')) and (
            not (root/'resumed.json').exists() or read('write').get('bound89')):
        from grounded89 import bindings
        require(read('write').get('bound89') and read('bindings89')==bindings(read('write'),verified),
                'Source assignments differ from inspected draft')
    require(sufficient(cited) and sufficient(verified) and
            len({institution(c['url']) for c in cited})>=3, 'Insufficient evidence')
    if staged:
        from editorial83 import blocks
        letters=[c for c in article.get_text() if c.isalpha()]
        require(letters and sum(c.isascii() for c in letters)>=0.9*len(letters),
                'Unexpected script for English article')
        require(list(map(str,blocks(article)))==list(map(str,blocks(BeautifulSoup(read('write')['body'],'html.parser')))),
                'Rendered blocks differ from reviewed draft')
    for c in cited:
        require(allowed(c['url']) and article.find('a', href=c['url']), 'Missing institutional citation')
        require(any(c['url']==e['url'] and c['excerpt']==e['excerpt'] for e in verified), 'Unknown excerpt')
    if (root/'block-index.json').exists() or ((root/'recovery-input.json').exists() and
            read('recovery-input')['original'] in ('49012316787','49011903493','49012612942')):
        from blocks864 import inventory
        require((root/'claim-audit.json').exists() and (root/'block-index.json').exists(),
                'Missing recovery audit')
        # JSON object keys are strings. Compare canonical index data after removing figures.
        current=inventory(dict(body=str(article),evidence_log=cited),verified)
        require(json.loads(json.dumps(current))==read('block-index'),'Published block structure changed')
        require(len({institution(e['url']) for e in cited})>=3,'Insufficient independent institutions')
    if (root/'claim-audit.json').exists():
        from editorial83 import blocks
        indexed=blocks(article)
        mapping=read('claim-audit')
        require(mapping['status']=='READY FOR REVIEW' and not mapping['rejected'] and not mapping['blockers'],'Claim audit not cleared')
        require(len(mapping['claims'])==len(cited),'Claim count mismatch')
        for row,claim in zip(mapping['claims'],cited):
            i,k=row['block'],row['source']
            require(0<=i<len(indexed) and 0<=k<len(verified),'Invalid source or block')
            require(claim['block']==i and row['claim']==claim['claim'] and
                    all(claim[field]==verified[k][field] for field in ('url','excerpt')) and
                    indexed[i].find('a',href=claim['url']),'Claim link mismatch')
    result = audit(str(article), cited)
    require(not result['blockers'] and read('review')['status']=='READY FOR REVIEW', 'Editorial checks failed')
    selection = read('selection') if (root/'selection.json').exists() else {}
    if selection.get('automatic'):
        require(all(p.get('visual_approved') is True for p in records['photos']), 'Missing photo review')
        require(read('write')['question']==selection['question'], 'Topic changed during writing')
        require(not read('review').get('blockers') and not read('review').get('rejected'), 'Outstanding review blockers')
        require(delivery['category']==selection['category'], 'Unexpected category')
        require(article.find('p') and len(article.p.get_text(strip=True))>=40, 'Missing opening answer')
        # The editor checks meaning. A fictional preference is the only
        # uncited prose allowed in a bound draft, and must carry its label.
        if read('write').get('bound89'):
            from grounded89 import bindings
            bindings(dict(read('write'),body=article.decode_contents()),verified)
    return dict(words=result['words'], photos=len(hashes), institutions=sorted({institution(e['url']) for e in cited}),
                title=delivery['title'], evidence=len(verified), cited=len({c['excerpt'] for c in cited}))


if __name__ == '__main__':
    import sys
    print('::notice::'+json.dumps(verify(Path(sys.argv[1]))))
