#!/usr/bin/env bash
# Refreshes data/contributions.json. Needs the gh CLI (GH_TOKEN in Actions).
set -euo pipefail
cd "$(dirname "$0")"
LOGIN="${LOGIN:-ThatPandaBean}"

gh api graphql -F login="$LOGIN" -f query='
query($login: String!) { user(login: $login) { contributionsCollection { contributionCalendar {
  totalContributions weeks { contributionDays { date contributionCount } } } } } }' \
  --jq '{total: .data.user.contributionsCollection.contributionCalendar.totalContributions,
         days: [.data.user.contributionsCollection.contributionCalendar.weeks[].contributionDays[]
                | {date, count: .contributionCount}]}' > data/contributions.json
