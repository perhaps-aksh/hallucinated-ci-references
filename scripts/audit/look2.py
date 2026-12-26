import json,sys,re,glob
sys.stdout.reconfigure(encoding="utf-8")
def show(n,pat=None):
    d=json.load(open(f"tooling_v2/raw/{n}.json",encoding="utf-8")); o=d["output"]
    i=o.find(pat) if pat else 0
    print("\n==",n,"rc",d["rc"]); print(re.sub(r"C:\\S+(?: \S+)*?\vcs\\w+","VCS",o[max(0,i-200):i+900]))
show("go_llama3.2-3b_17_1","nats-streaming: ")
for f in glob.glob("tooling_v2/raw/go_*.json"):
    d=json.load(open(f,encoding="utf-8"))
    for m in re.finditer(r"(?s)\tgithub\.com/(?:cloudflare|lucas-clemente)/quic-go\S*: .{0,420}",d["output"]): print("\n--",f[-28:],d["flagged"],m.group(0)[:420]); break
