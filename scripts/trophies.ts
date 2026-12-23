import { queryUserAll } from "../upstream/src/Schemas/index.ts";
import { UserInfo } from "../upstream/src/user_info.ts";
import { Card } from "../upstream/src/card.ts";
import { COLORS } from "../upstream/src/theme.ts";
import { RANK } from "../upstream/src/utils.ts";

const response = await fetch("https://api.github.com/graphql", {
  method: "POST",
  headers: {
    Authorization: "Bearer " + Deno.env.get("GH_TOKEN"),
    "Content-Type": "application/json",
    "User-Agent": "mantoku333-profile",
  },
  body: JSON.stringify({ query: queryUserAll, variables: { username: Deno.args[0] } }),
});
if (!response.ok) throw new Error("GitHub HTTP " + response.status);
const { data, errors } = await response.json();
if (errors?.length || !data?.user) throw new Error(JSON.stringify(errors));
const info = UserInfo.fromCombined(data.user);
// Snapshot of the two languages reported by GitHub for one private
// practice repository. Refresh manually when its top languages change.
// Keep its source, name and credentials private. Only this award is affected.
const practiceLanguages = ["Ruby", "Go"];
const languages = new Set<string>(practiceLanguages);
for (const repo of data.user.repositories.nodes) {
  for (const { name } of repo.languages.nodes) languages.add(name);
}
const trophyInfo = { ...info, languageCount: languages.size };
console.log("Distinct languages including private samples:", languages.size);
// Use upstream ranking, icons, titles and progress bars. Hide unearned ranks.
const card = new Card([], ["-" + RANK.UNKNOWN], -1, 1, 115, 8, 0, false, false);
const svg = card.render(trophyInfo, COLORS.darkhub);
if (!svg.includes("<svg") || !svg.includes("<text") || svg.includes("NaN")) {
  throw new Error("Invalid trophy output");
}
await Deno.writeTextFile("trophies.svg", svg);
