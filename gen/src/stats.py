"""Lê os números do ano no GitHub e grava stats.json ao lado deste arquivo."""
import datetime
import json
import os
import urllib.request
from pathlib import Path

now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3)))
query = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
contributionsCollection(from:$from,to:$to){contributionCalendar{totalContributions
weeks{contributionDays{date contributionCount}}}}}}"""
body = {"query": query, "variables": {
    "login": os.environ["LOGIN"], "from": f"{now.year}-01-01T00:00:00-03:00", "to": now.isoformat()}}
req = urllib.request.Request("https://api.github.com/graphql", json.dumps(body).encode(),
                             {"Authorization": "bearer " + os.environ["GH_TOKEN"]})
with urllib.request.urlopen(req, timeout=30) as r:
    cal = json.load(r)["data"]["user"]["contributionsCollection"]["contributionCalendar"]

counts = [d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]]
run = streak = 0
for c in counts:
    run = run + 1 if c else 0
    streak = max(streak, run)
stats = {"year": now.year, "total": cal["totalContributions"], "streak": streak,
         "best": max(counts, default=0), "days": sum(1 for c in counts if c)}
print(stats)
Path(__file__).with_name("stats.json").write_text(json.dumps(stats))
