"""Independent explicit prerequisites; numbering deliberately contains gaps."""
from support.native_plan_authoring import setup
from support.plan_graph import aid, carrier
from support.plan_sources import token


def ref(number,plan,entry):
    return {'relation_id':'REL-'+token(number),'plan_id':aid('IPLAN',plan),'entry_id':aid('PENTRY',entry)}


def project(root,*,completed=(2,5,13)):
    setup(root,with_plan=False)
    paths=[carrier(root,10,[{'n':n,'label':'A.'+str(n),'implemented':n in completed} for n in (2,3,4,5)]),
        carrier(root,11,[{'n':13,'label':'B.3','implemented':13 in completed}]),
        carrier(root,12,[{'n':21,'label':'C.1'}],prerequisites=[ref(101,10,2),ref(102,10,5),ref(103,11,13)])]
    return paths


def values(root):
    from specroad.storage.project import ProjectSource
    from specroad.storage.resource_discovery import current_model_paths
    from specroad.model.paths import PathClass
    source=ProjectSource(root)
    return [p.data for path in current_model_paths(source) if source.classify(path) is PathClass.PLAN
        for p in source.read_plan(path).projections]
