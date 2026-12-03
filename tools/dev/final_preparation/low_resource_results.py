"""Pure completeness/metric assessment, separate from process and preflight I/O."""
from analyzer_benchmark.records import number, object_bytes
from .files import require
from .performance_results import assess, complete_result

MIB=1024**2


def output_metrics(case, raw, observation):
    result=dict(cpu_seconds=observation['cpu_seconds'],wall_ns=observation['wall_ns'],maxrss_bytes=observation['maxrss_bytes'])
    if case['kind']=='preflight':
        value=object_bytes(raw)
        require(value['format_version']==1 and value['kind']=='specroad-preflight-observation'
            and value['complete'] is True and value['handler_executed'] is False
            and value['release_accepted'] is False, 'invalid_preflight_observation')
        p=value['preflight']
        require(p['preflight_passed'] is True and p['model_loaded'] is False
            and p['normal_operation_started'] is False and p['write_authorized'] is False, 'impure_preflight')
        directories={'.','.specroad','.specroad/locks','.specroad/transactions','.specroad/recovery','.specroad/write-state'}
        files=directories|{'specroad.json','.specroad/locks/project.json','.specroad/write-state/pending.json'}
        require(value['accesses'] and all(event in ('open','os.listdir','os.scandir') and path in
            (files if event=='open' else directories-{'.'}) for event,path in value['accesses']), 'history_or_model_accessed')
        for name in ('cpu_ns','wall_ns','bootstrap_rss_bytes','maxrss_bytes','additional_rss_bytes'): number(value[name])
        require(value['additional_rss_bytes']==max(0,value['maxrss_bytes']-value['bootstrap_rss_bytes']), 'preflight_rss_baseline')
        result=dict(cpu_seconds=value['cpu_ns']/1e9,wall_ns=value['wall_ns'],maxrss_bytes=value['additional_rss_bytes'])
    elif case['kind']=='functions':
        value=object_bytes(raw)
        from specroad.model.plan_command_ids import COMMANDS
        require(value['format_version']==1 and value['kind']=='specroad-low-resource-functions' and value['complete'] is True
            and value['plan_write_commands']==sorted(COMMANDS) and value['final_acceptance']=='pending'
            and value['release_accepted'] is False, 'incomplete_low_resource_functions')
        require(type(value['requirement_count']) is int and value['requirement_count']>0, 'full_requirement_inventory_required')
        limits=value['process_limits']
        require(len(limits['cpu_affinity'])==1 and all(type(n) is int and n>=0 for n in limits['cpu_affinity'])
            and limits['address_space_limit_bytes']==[512*MIB]*2, 'missing_native_process_limits')
        require(number(observation['maxrss_bytes'])<=256*MIB, 'low_resource_memory_target_exceeded')
        from specroad.cli.result_schemas import validate_result_document
        require(set(COMMANDS)=={r['result']['command'] for r in value['results'] if r['result']['command'] in COMMANDS}, 'missing_plan_write_function')
        required={('environment','check'),('validate',),('query','--type'),('proposal','check'),('render',),
            ('plan','progress'),('plan','coverage'),('plan','impact'),('plan','context'),
            ('bundle','create'),('bundle','verify'),('bundle','extract')}
        origins={tuple(r['command'][:1] if r['command'][0]=='render' else r['command']) for r in value['results']}
        require(required<=origins, 'missing_low_resource_function')
        resumed=set()
        for row in value['results']:
            validate_result_document('json-envelope-v2',row['result'])
            require(row['result']['status']=='success' and row['result']['summary']['complete'] is True
                and row['result']['summary']['runtime']['profile']=='constrained'
                and row['result']['summary']['runtime']['effective_budgets']['memory']['value']==256*MIB
                and row['delivered'] is not None, 'incomplete_function_result')
            if row['checkpoints']:
                require(row['result']['command']=='work.resume', 'unfinished_native_work')
                resumed.add(tuple(row['command']))
                for left,right in zip(row['checkpoints'],row['checkpoints'][1:]):
                    require(right['generation']>left['generation'] and right['completed_units']>left['completed_units'], 'nonadvancing_work')
            if row['command'][0]=='query':
                q=row['delivered']
                require(q['total']==q['returned']==len(q['items'])==value['requirement_count']
                    and q['truncated'] is False, 'partial_function_query')
            if row['command']==['proposal','check']:
                p=row['delivered'];validate_result_document('proposal-check-v1',p)
                require(p['passed'] is True and p['full_semantic_validation'] is True
                    and p['approval_granted'] is False and p['write_authorized'] is False, 'partial_function_proposal')
        require({('plan','context'),('proposal','check')}<=resumed,'real_native_continuations_required')
    elif case['kind']=='validation':
        value=complete_result(raw)
        runtime=value['summary']['runtime']
        require(value['command']=='validate' and runtime['profile']=='constrained'
            and runtime['effective_budgets']['memory']['value']==256*MIB, 'constrained_validation_required')
    # Help is intentionally judged by process success, never human output text.
    elif case['case_id']!='help':
        value=complete_result(raw)
        require(value['command']==case['case_id'], 'wrong_bootstrap_command')
    return result


def assess_case(case, rows):
    if case['kind']=='functions':
        require(len(rows)==1 and rows[0]['trial']=='functional', 'single_complete_functional_trial_required')
        row=rows[0]
        ok=(type(row['exit_code']) is int and row['exit_code']==0 and row['complete'] is True
            and row['invalid_window_reasons']==[] and number(row['maxrss_bytes'])<=256*MIB)
        return dict(target_status='complete_functions' if ok else 'failed',final_acceptance='pending',release_accepted=False)
    return assess(rows,case['limits']) if len(rows)==6 else dict(target_status='incomplete',final_acceptance='pending',release_accepted=False)
