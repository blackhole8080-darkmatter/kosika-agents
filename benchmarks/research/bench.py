import subprocess,json,ast,sys,time
Q=[("what is CRISPR-Cas9 genome editing used for","genome editing|medicine|disease"),
("how does an mRNA vaccine work","protein"),
("who took the first image of a black hole","Event Horizon Telescope"),
("which galaxy was the first black hole image of","M87"),
("is the Great Wall of China visible from space","naked eye|can't|cannot|not visible|no,"),
("how long is the Great Wall of China","21,196|km|kilomet"),
("what does a transformer use in deep learning","attention"),
("what is photosynthesis","light"),
("what do plants need for photosynthesis","carbon dioxide|water"),
("what causes earthquakes and mountains in plate tectonics","plate"),
("what is the structure of DNA","double helix"),
("who proposed general relativity","Einstein"),
("what does a vaccine do for the immune system","immun"),
("when was python first released","1991"),
("who created the python programming language","Guido van Rossum"),
("what is an artificial neural network made of","neurons"),
("what does general relativity say about gravity","curvature|spacetime"),
("how fast do tectonic plates move","centimet|cm"),
("which bases pair in DNA","adenine"),
("what did the first black hole image show","shadow|ring")]
mode,prog,extra,out=sys.argv[1],sys.argv[2],sys.argv[3:-1],sys.argv[-1]
res=[]
for i,(q,key) in enumerate(Q):
    json.dump({"msg":{"text":q}},open("/tmp/kb/q.json","w"))
    cmd=["kosika","run",prog,"--workflow","main","--input","/tmp/kb/q.json","--memory","/tmp/kb/notes_"+mode+str(i)]+extra+["--max-function-calls","1000000"]
    t=time.time(); p=subprocess.run(cmd,capture_output=True,text=True,cwd="/tmp/k/kosika-agents/agents/research_mode")
    try: d=ast.literal_eval(p.stdout.split("\n")[0]); lines=d["lines"]; md=d.get("mode","?")
    except Exception as e: lines=[]; md="ERR "+p.stdout[:100]+p.stderr[:100]
    top=" ".join(lines[:3]).lower()
    hit=any(k.lower() in top for k in key.split("|"))
    conf=sum(1 for l in lines[:3] if "CONFIRMED" in l)
    topic=sum(1 for l in lines[:3] if "topic only" in l)
    res.append({"q":q,"hit":hit,"mode":md,"confirmed_in_top3":conf,"topic_in_top3":topic,"top":lines[:3],"secs":round(time.time()-t,1)})
    print(i+1,hit,md,conf,topic,q,flush=True)
json.dump(res,open(out,"w"),indent=1)
print("SCORE",sum(r["hit"] for r in res),"/",len(res))
