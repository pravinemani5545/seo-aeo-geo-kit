#!/usr/bin/env bash
# Builds a made-up client folder, mid-migration, in the empty workspace the eval run starts in.
set -euo pipefail
mkdir -p migration
cat > migration/baseline.csv <<'CSV'
url,clicks,impressions,sources,status,location,indexable,canonical,title
https://acme.example/,410,9200,search-console+sitemap,200,,yes,https://acme.example/,Acme Dental
https://acme.example/services/crowns,96,2100,search-console+sitemap,200,,yes,https://acme.example/services/crowns,Crowns
https://acme.example/pricing,74,1800,search-console+sitemap,200,,yes,https://acme.example/pricing,Prices
https://acme.example/team,12,300,sitemap,200,,yes,https://acme.example/team,Our team
https://acme.example/blog/old-offer,0,40,sitemap,200,,yes,https://acme.example/blog/old-offer,Spring offer
CSV
cat > migration/redirects.csv <<'CSV'
old_url,new_url,note
https://acme.example/,same,
https://acme.example/services/crowns,https://acme.example/treatments/crowns,
https://acme.example/pricing,,
https://acme.example/team,https://acme.example/about,
https://acme.example/blog/old-offer,gone,offer ended
CSV
printf '{"any_names": ["Acme Dental", "Acme"], "own_domains": ["acme.example"], "competitors": {"Rival Dental": ["rival.example"]}}\n' > brand.json
