"""Reproducible technical review inputs, without creating human decisions."""
import ast
import json
from pathlib import Path
import zipfile

from build_core import build_core
from verification_support.identity import source_identity
from verification_support.catalog import load_catalog
from reviews.contracts import canonical, validate_module, digest as review_digest
from reviews.evidence import item_binding, assess
from reviews.repository import load_repository
from reviews.summary import render_summary
from .review_contract import DOCUMENTS, REVIEW_TOOLS, TASKS, technical_module
from .review_validation import original_review_state, verify_structure
from .files import destination, digest, encoded, inventory, regular, require, write


def contracts():
    from specroad.cli.commands import builtin_registry
    from specroad.cli.self_description import describe_command
    registry = builtin_registry()
    return {c.command_id:describe_command(registry,c.command_id) for c in registry.commands}


def build_distribution(root, output):
    module, pyz = build_core(root/'src', output)
    # Keep every native module byte, normalizing only ZIP container metadata.
    pyz.unlink()
    with zipfile.ZipFile(pyz,'x',compression=zipfile.ZIP_STORED) as archive:
        for path in sorted(p for p in module.rglob('*') if p.is_file()):
            info = zipfile.ZipInfo(path.relative_to(module).as_posix(),(1980,1,1,0,0,0))
            info.create_system=3;info.external_attr=0o100644 << 16
            archive.writestr(info,regular(path))
    return ast.literal_eval(ast.parse(regular(module/'specroad/_build.py')).body[1].value)


def review_inputs(stage):
    """Tiny native projects and byte-bound B/O/T inputs, never a human oracle."""
    from .fixtures import generate, identity
    from specroad.storage.plan_markdown import parse_plan
    generated = generate(stage/'examples', artifacts=4, relations=2, normative_bytes=0,
                         plans=2, depth=2, overlap=2)
    project = stage/'examples/project'
    plans = sorted(project.rglob('*.md'))
    source = parse_plan(regular(plans[0]), path=plans[0].relative_to(project).as_posix(), id_prefix='SR')
    leaf = identity('PENTRY',2)
    for side, fields in [('base',{}), ('ours',{'title':'Eigene Bearbeitung','implemented':True,'revision':2}),
                         ('theirs',{'title':'Andere Bearbeitung','revision':2})]:
        candidate = source.replace_fields({leaf:fields},expected_file_sha256=source.file_sha256)
        write(stage, 'examples/merge/'+side+'.md', candidate.source_bytes)
    value = dict(format_version=1,synthetic=True,release_accepted=False,
        project='examples/project',fixture_sha256=generated['fixture_sha256'],
        plan_ids=[identity('IPLAN',1),identity('IPLAN',2)], leaf_ids=[leaf,identity('PENTRY',4)],
        requirement_ids=[identity('REQ',i) for i in range(1,4)],
        merge=dict(base='examples/merge/base.md',ours='examples/merge/ours.md',theirs='examples/merge/theirs.md'),
        exercise=['Copy the project before any write; preserve these sealed originals.',
                  'Compare progress, readiness, coverage and impact in pretty and JSON.',
                  'Use the three native merge sources: conflicting leaf titles require explicit resolution.',
                  'Complete the first leaf, then change its bound Requirement: inspect stale impact and explicitly rebind.',
                  'Compare rejected Normal and explicit Force on a disposable copy using the published request schema.'],
        outcomes='not_executed; current native behavior and all review criteria still require actual examination')
    write(stage,'review-inputs.json',encoded(value))


def prepare_reviews(root, output):
    root = Path(root).resolve()
    require_preparer_source(root)
    source = source_identity(root)
    catalog = load_catalog(root/'verification')
    modules, reports = load_repository(root/'reviews')
    require('technical-acceptance' not in modules, 'generated_review_module_collision')
    originals = {name:regular(root/name) for name in DOCUMENTS}
    original_modules = {name:regular(root/'reviews/modules'/ (name+'.json')) for name in modules}
    with destination(output) as stage:
        build = build_distribution(root,stage/'distribution')
        for name,raw in originals.items():
            write(stage,'inputs/'+name,raw)
        for name in REVIEW_TOOLS:
            write(stage,'reviews/'+name,regular(root/'reviews'/name))
        for name in ('docs/development/reviews/Contributing.md', 'reviews/licenses/language-corpus-MIT.txt'):
            write(stage,name,regular(root/name))
        write(stage,'reviews/results/.gitkeep',b'')
        for name,raw in original_modules.items():
            write(stage,'reviews/modules/'+name+'.json',raw)
        review_inputs(stage)
        description = contracts()
        write(stage,'cli-contracts.json',encoded(description))
        inputs = dict(format_version=1,source_sha256=source,build=build,
            specification_sha256=catalog.specification_sha256,catalog_sha256=catalog.catalog_sha256,
            files=inventory(stage), tests_executed=False, resource_measurements_executed=False)
        raw_inputs = encoded(inputs)
        write(stage,'artifacts.json',raw_inputs)
        module = technical_module(digest(raw_inputs))
        write(stage,'reviews/modules/technical-acceptance.json',canonical(module)+b'\n')
        write(stage,'reviews/README.md',render_summary({**modules,module['id']:module},
            [assess(m,[]) for m in [*modules.values(),module]]).encode('utf-8'))
        states = {name:dict(module_sha256=review_digest(value),
            item_sha256={i['id']:item_binding(value,i) for i in value['items']}) for name,value in modules.items()}
        states[module['id']] = dict(module_sha256=review_digest(module),
            item_sha256={i['id']:item_binding(module,i) for i in module['items']})
        original_state = original_review_state(root,reports)
        result = dict(format_version=1,kind='specroad-technical-review-package',
            source_sha256=source,artifacts_sha256=digest(raw_inputs),review_bindings=states,
            original_review_state=original_state,
            new_review_state=assess(module,[]),human_acceptance='pending',release_accepted=False,
            next_after_technical_preparation='20.i.W',human_completion_after='20.m.C',
            original_review_results='refer_to_original_repository_without_copying_personal_records',
            files=inventory(stage))
        require_preparer_source(root)
        require(original_review_state(root,load_repository(root/'reviews')[1])==original_state,'review_evidence_changed')
        require(source_identity(root)==source and all(regular(root/name)==raw for name,raw in originals.items()),
                'review_source_changed')
        write(stage,'review-package.json',encoded(result))
    return result


def verify_reviews(directory, expected_sha256, *, current_root=None):
    directory = Path(directory)
    raw = regular(directory/'review-package.json')
    require(digest(raw)==expected_sha256, 'review_package_binding_mismatch')
    value = json.loads(raw)
    require(value['format_version']==1 and value['kind']=='specroad-technical-review-package', 'unknown_review_package')
    files = inventory(directory);files.pop('review-package.json')
    require(files == value['files'], 'review_artifact_changed')
    require(digest(regular(directory/'artifacts.json')) == value['artifacts_sha256'], 'review_manifest_changed')
    require(value['human_acceptance']=='pending' and value['release_accepted'] is False, 'fabricated_acceptance')
    verify_structure(directory,value)
    if current_root is not None:
        require_preparer_source(Path(current_root))
        require(original_review_state(Path(current_root),load_repository(Path(current_root)/'reviews')[1]) ==
                value['original_review_state'],'review_evidence_stale')
        require(contracts()==json.loads(regular(directory/'cli-contracts.json')),'review_contract_stale')
        require(source_identity(current_root) == value['source_sha256'], 'review_source_stale')
        for name in DOCUMENTS:
            require(regular(Path(current_root)/name)==regular(directory/'inputs'/name),'review_document_stale')
    return value


def require_preparer_source(root):
    """The passive CLI descriptions must originate in the requested source tree."""
    import specroad.cli.commands as active
    require(Path(active.__file__).resolve()==(Path(root)/'src/specroad/cli/commands.py').resolve(),
            'different_loaded_core')
    require(Path(__file__).resolve()==(Path(root)/'tools/dev/final_preparation/review_package.py').resolve(),
            'different_loaded_preparer')
