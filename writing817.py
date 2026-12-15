"""Soft paragraph budgets for new outlines only. No inference of factual support."""
from writing811 import words

INSTRUCTION="""write one paragraph sharing target_words across all three strings. Each string
can contain several short sentences. In pN explain the core point for this reader. In
detail_pN unpack distinct concrete details from this excerpt. In use_pN explain when the
point applies and where it stops. Keep qualifications with the claims they limit. Omit
optional strings (return empty strings) if they add nothing. Never turn a possibility into
advice, assign a count to a different step, or fill space by restating a point. """

def allocate(fields):
    rows=[row for key,row in fields.items() if key!='example']
    total=sum(row['target_words'] for row in rows)
    for row in rows:
        # Capacity is a planning heuristic, not a word minimum. No mandatory
        # floor on thin evidence; unused space goes only to richer slots.
        n=words(row['excerpt'])
        row['capacity817']=min(82,12+2*n+min(26,3*max(0,n-4))+4*min(3,len(row['qualifiers'])))
        row['target_words']=min(row['target_words'],row['capacity817'])
    left=total-sum(row['target_words'] for row in rows)
    while left:
        eligible=[r for r in rows if r['target_words']<r['capacity817']]
        if not eligible:
            break
        for row in eligible[:left]:
            row['target_words']+=1
            left-=1

def adjust(group,over,remaining):
    # Amortize the deviation over all outstanding paragraphs, not just this batch.
    delta=max(-10,min(20,round(over/remaining)))
    return {key:dict(row,target_words=min(row['capacity817'],
                max(min(24,row['target_words']),row['target_words']-delta)))
            for key,row in group.items()}
