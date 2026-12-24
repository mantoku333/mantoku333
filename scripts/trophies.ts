import { queryUserAll } from "../upstream/src/Schemas/index.ts";
import { UserInfo } from "../upstream/src/user_info.ts";
import { Card } from "../upstream/src/card.ts";
import { TrophyList } from "../upstream/src/trophy_list.ts";
import { COLORS } from "../upstream/src/theme.ts";
import { RANK } from "../upstream/src/utils.ts";

// Search counts distinct PRs, including closed PRs and comment-only reviews.
// With the repository token, combine public searches with a numeric snapshot.
const username = Deno.args[0];
if (!/^[a-zA-Z0-9-]+$/.test(username)) throw new Error("Invalid owner");
const snapshot = Deno.env.get("PRIVATE_COUNTS");
const filter = snapshot ? " is:public" : "";
const query = queryUserAll.replace("user(login:", `
    authored: search(type: ISSUE, query: "is:pr author:${username}${filter}") { issueCount }
    reviewed: search(type: ISSUE, query: "is:pr reviewed-by:${username} -author:${username}${filter}") { issueCount }
    user(login:`);
const response = await fetch("https://api.github.com/graphql", {
  method: "POST",
  headers: {
    Authorization: "Bearer " + Deno.env.get("GH_TOKEN"),
    "Content-Type": "application/json",
    "User-Agent": "mantoku333-profile",
  },
  body: JSON.stringify({ query, variables: { username } }),
});
if (!response.ok) throw new Error("GitHub HTTP " + response.status);
const { data, errors } = await response.json();
if (errors?.length || !data?.user) throw new Error("Trophy query failed");
const base = UserInfo.fromCombined(data.user);
const counts = snapshot ? JSON.parse(snapshot) : {
  prs: 0, reviews: 0, repos: 0, issues: 0, stars: 0, languages: 0,
};
for (const n of [counts.prs, counts.reviews, counts.repos, counts.issues,
  counts.stars, counts.languages, data.authored.issueCount, data.reviewed.issueCount]) {
  if (!Number.isSafeInteger(n) || n < 0) throw new Error("Invalid trophy count");
}
// Never add private commits again: upstream already includes restricted contributions.
const info = {
  ...base,
  totalPullRequests: data.authored.issueCount + counts.prs,
  totalReviews: data.reviewed.issueCount + counts.reviews,
  totalRepositories: base.totalRepositories + counts.repos,
  totalIssues: base.totalIssues + counts.issues,
  totalStargazers: base.totalStargazers + counts.stars,
  languageCount: Math.max(base.languageCount, counts.languages),
};
console.log(snapshot ? "Public activity + private snapshot" : "Live activity");
// Use upstream ranking, icons, titles and progress bars. Hide unearned ranks.
const ranks = ["-" + RANK.UNKNOWN];
const earned = new TrophyList(info);
earned.filterByHidden();
earned.filterByRanks(ranks);
earned.sortByRank();
const titles = earned.getArray.slice(0, 5).map(t => t.filterTitles[0]);
if (!titles.length || titles.some(t => !t)) throw new Error("Missing trophy titles");
const card = new Card(titles, ranks, -1, 1, 115, 8, 0, false, true);
const svg = card.render(info, COLORS.darkhub);
if (!svg.includes("<svg") || !svg.includes("<text") || svg.includes("NaN")) {
  throw new Error("Invalid trophy output");
}
await Deno.writeTextFile("trophies.svg", svg);
