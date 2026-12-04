"""Timeout-respecting fake-clock control: unspoken versus initially explicit need."""
from __future__ import annotations
import argparse
import copy
import json
from types import SimpleNamespace

from focused import B, definitions, targets
import e2e_src as E

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("target",choices=["source","artifact"])
    parser.add_argument("jsonl")
    args=parser.parse_args()
    agents=targets(args.target)
    B.with_history=lambda current=None:dict(current or agents)
    clock_probe=definitions("r08_time_and_ranking.py")
    count=0
    with open(args.jsonl,"w") as log:
        for seconds in (0,20,30):
            for explicit in (False,True):
                for key,agent in agents.items():
                    clock=clock_probe.FakeClock()
                    saved=agent.time
                    agent.time=clock
                    query=E.BASE+(" It must be Wi-Fi 6." if explicit else "")
                    compiled=E.compiled(query,cheapest=False,ledger=False)
                    if explicit:
                        compiled["items"][0]["constraints"].append({"id":"c-wifi","field":"wifi_standard","op":"eq","value":"Wi-Fi 6","unit":"","hard":True,"quote":"It must be Wi-Fi 6.","exact":False})
                    world=B.World(E.catalog(),query,max_steps=38,shopper=clock_probe.shopper_factory())
                    model=B.H.Model(world,compiled,observe_hook=E.observe,relation_hook=E.relation,reply_hook=clock_probe.reply)
                    original_post=model.post
                    dispatches=[]
                    def post(path,*,json_data):
                        if path != "/environment/call":
                            start=clock.t
                            timeout=float(model.timeout)
                            clock.t+=min(seconds,timeout)
                            dispatches.append({"start_elapsed":start-1000,"timeout":timeout,"elapsed":min(seconds,timeout)})
                            if seconds>timeout:
                                model.requests.append(copy.deepcopy(json_data))
                                return SimpleNamespace(data=None,error={"type":"timeout","message":"synthetic response exceeded actual requested timeout"})
                        return original_post(path,json_data=json_data)
                    model.post=post
                    agent.ProxyClient=lambda **kwargs:model
                    events=[]
                    exception=None
                    try:
                        agent.run_episode(world.episode(),telemetry=events)
                    except Exception as error:
                        exception=repr(error)
                    finally:
                        agent.time=saved
                    count+=1
                    record={"agent":key,"target":args.target,"seconds_per_call":seconds,"explicit_wifi":explicit,"outcome":world.outcome,"elapsed":clock.t-1000,"steps":len(world.calls),"questions":len(world.messages),"messages":world.messages,"actions":world.calls,"observations":world.observations,"dispatches":dispatches,"exception":exception,"events":events}
                    log.write(json.dumps(record,default=str)+"\n")
                    print(key,seconds,"explicit="+str(explicit),world.outcome,"elapsed="+str(record["elapsed"]),"questions="+str(record["questions"]),"exception="+str(exception))
    print("ASSESSMENT_ACTUAL_ENTRYPOINT_RUNS",count)

if __name__ == "__main__":
    main()
