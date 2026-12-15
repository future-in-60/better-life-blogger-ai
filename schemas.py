def schema_for(stage):
    string={'type':'string'}
    def array(item): return {'type':'array','items':item}
    def obj(fields,required=None): return {'type':'object','properties':fields,'required':list(fields) if required is None else required}
    common={'status':{'type':'string','enum':['READY FOR REVIEW','HOLD','NEEDS REVISION']},'blockers':array(string)}
    integer={'type':'integer'}
    if stage=='topic814':
        return obj(dict(overlaps=array(string),ideas=array(obj(dict(category=string,question=string,ids=array(integer),
                                            terms=array(string),photos=array(string))))))
    if stage=='outline89':
        return obj(dict(sections=array(obj(dict(heading=string,sources=array(integer))))))
    if stage=='example89':
        return obj(dict(example=string))
    if stage=='repair_plan':
        ids=dict(array(dict(integer,minimum=0)),minItems=1)
        return obj(dict(plans=array(obj(dict(block=integer,sources=ids)))))
    if stage=='repair_blocks': return obj(dict(parts=array(obj(dict(block=integer,source=integer,text=string)))))
    if stage=='repair_parts': return obj(dict(parts=array(obj(dict(text=string,source={'type':'integer'})))))
    if stage=='claim_audit': return obj(dict(common,rejected=array({'type':'integer'}),claims=array(obj(dict(block={'type':'integer'},source={'type':'integer'},claim=string)))))
    if stage=='block_review':
        from scope813 import DIMENSIONS
        return obj(dict(common,rejected=array(integer),reader_notes=obj({k:string for k in DIMENSIONS})))
    if stage=='source_check': return obj(dict(common,excerpts=array(string)))
    if stage=='metadata': return obj(dict(common,title=string,description=string,category={'type':'string','enum':['Relationships','Personal Growth','Hobbies','Lifestyle']},overlap_url=string))
    if stage=='body': return obj(dict(common,body=string,evidence_log=array(obj({'claim':string,'source_id':{'type':'integer'}}))))
    if stage=='review': return obj(dict(common,findings=array(string)),['status','blockers'])
    if stage in ('urls','queries','excerpts'): return obj({stage:array(string)})
    if stage=='photo_plan': return obj({'photos':array(obj({'query':string,'section':{'type':'integer'}}))})
    if stage=='selection': return obj({'question':string})
    return None
