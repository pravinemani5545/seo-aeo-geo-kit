#!/usr/bin/env bash
# Builds a made-up client folder in the empty workspace the eval run starts in.
set -euo pipefail
cat > tracker.csv <<'CSV'
id,audit,priority,action,owner,due,status,status_date,evidence,notes
1,2026-10-15,critical,Remove the noindex tag from /services,Claude,2026-10-22,verified,2026-10-20,findings/technical.md,
2,2026-10-15,critical,Decide which of the two Business Profiles is real,Sam (client),2026-10-20,waiting-client,2026-11-10,findings/local.md,Asked Sam on 2026-10-23
3,2026-10-15,high,Add Organization and Service schema,Claude,2026-10-29,done,2026-11-06,findings/schema.md,
4,2026-10-15,medium,Publish the crowns service page,Claude,2026-12-15,open,2026-10-15,findings/content.md,
5,2026-10-15,medium,Publish the whitening service page,Claude,2026-12-15,open,2026-10-15,findings/content.md,
6,2026-10-15,medium,Ask the two local directories the engines cite to list Acme,Operator,2026-12-20,open,2026-10-15,findings/ai-visibility.md,
CSV
cat > worklog.csv <<'CSV'
date,id,type,summary,urls,by,proof
2026-10-20,2026-10-15:1,code,Removed the noindex tag from /services,https://acme.example/services,operator,commit 4f2a9c1
2026-11-06,2026-10-15:3,schema,Added Organization and Service schema to 6 pages,https://acme.example/services,operator,commit 91be0d7
CSV
printf '{"any_names": ["Acme Dental", "Acme"], "own_domains": ["acme.example"], "competitors": {"Rival Dental": ["rival.example"]}}\n' > brand.json
