"""Production schedule. A code push only packages the last verified observations."""
import os
import sys
import recovery513 as rec

SCHEDULES = {'37 22 * * *':'daily', '37 10 * * *':'evening',
             '37 4,16 * * *':'roads', '37 1,7,13,19 * * *':'rail',
             '7 * * * *':'retry', '37 0,2,3,5,6,8,9,11,12,14,15,17,18,20,21,23 * * *':'retry'}

def mode(event, cron):
    if event=='push':
        return 'release'
    if event=='workflow_dispatch':
        return 'daily'
    if event=='schedule':
        return SCHEDULES[cron]
    raise ValueError('unknown trigger')

def plan():
    action=mode(os.environ['GITHUB_EVENT_NAME'], os.getenv('CRON',''))
    if action=='retry' and rec.DB.exists() and not rec.due(rec.read_state(), rec.now()):
        action='idle'
    with open(os.environ['GITHUB_OUTPUT'],'a') as out:
        print('mode='+action,file=out)
    print('Atlas update mode',action)

def run(action, seconds=540):
    if action not in {'daily','evening','roads','rail','retry','release'}:
        raise ValueError('unknown mode')
    state=rec.read_state()
    rec.start(seconds)
    if action=='release':
        # Bootstrap old fallback markers, without marking any source successful.
        rec.save(state)
        print('Release from verified observations. No government layers refreshed.')
        return
    moment=rec.now()
    scheduled=rec.ALL if action=='daily' else (rec.ROAD | rec.ENV if action=='evening'
                                           else rec.ROAD if action=='roads' else set())
    queue=rec.due(state,moment)
    delayed=queue-scheduled
    wanted=scheduled | queue
    # Retry-After is a lower bound, including on normal intervals.
    waiting={k for k,r in state.items() if r['reason']=='rate_limit' and r['next'] and r['next']>rec.stamp(moment)}
    wanted-=rec.linked(waiting)
    print('Mode',action,'due',sorted(wanted),'selective retry',sorted(delayed))
    if not wanted:
        if not rec.DB.exists():
            rec.save(state)
        return
    # Prioritise time-sensitive permits, then 3 independent land families.
    if wanted & rec.ENV:
        import environment
        environment.sync(only=None if rec.ENV<=scheduled and rec.ENV<=wanted and 'eia' not in queue else wanted & rec.ENV)
    if wanted & rec.ROAD:
        import works
        keys=wanted & rec.ROAD
        works.sync(only=None if keys==rec.ROAD and rec.ROAD<=scheduled and 'permits' not in queue else keys)
    if wanted & rec.EXTRA:
        import extra511
        extra511.sync(only=wanted & rec.EXTRA)
    if wanted & rec.LAND:
        import lands
        lands.sync(only=wanted & rec.LAND)
    if wanted & rec.PROJECTS:
        import build
        keys=wanted & rec.PROJECTS
        build.run(only=None if keys==rec.PROJECTS and action=='daily' else keys,allow_verified=True)
        import replay
        replay.capture()
    if not (wanted-{'eia','permits'}) <= rec.results.keys() or not (queue & wanted)<=rec.results.keys():
        raise ValueError('partial queue execution')
    if not rec.results.keys()<=wanted:
        raise ValueError('refreshed unrelated feed')
    fresh=rec.finish(state,delayed)
    rec.save(fresh)
    affected=[k for k in fresh if fresh[k]['status']=='fallback']
    print('Updated',sorted(rec.results),'retained',sorted(affected))
    if affected:
        print('::warning::Retained verified data for '+', '.join(sorted(affected)))

if __name__=='__main__':
    if sys.argv[1]=='plan':
        plan()
    else:
        run(sys.argv[1],seconds=120 if '--probe' in sys.argv else 540)
