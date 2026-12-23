import { queryUserAll } from "../upstream/src/Schemas/index.ts";
import { UserInfo } from "../upstream/src/user_info.ts";
import { Card } from "../upstream/src/card.ts";
import { COLORS } from "../upstream/src/theme.ts";
import { RANK } from "../upstream/src/utils.ts";

// Count the top three languages per repository instead of upstream's two.
// Keep the ranking thresholds and all other metrics unchanged.
const query = queryUserAll.replace("languages(first: 2,", "languages(first: 3,");
if (query === queryUserAll) throw new Error("Check upstream language query");
const response = await fetch("https://api.github.com/graphql", {
  method: "POST",
  headers: {
    Authorization: "Bearer " + Deno.env.get("GH_TOKEN"),
    "Content-Type": "application/json",
    "User-Agent": "mantoku333-profile",
  },
  body: JSON.stringify({ query, variables: { username: Deno.args[0] } }),
});
if (!response.ok) throw new Error("GitHub HTTP " + response.status);
const { data, errors } = await response.json();
if (errors?.length || !data?.user) throw new Error(JSON.stringify(errors));
const info = UserInfo.fromCombined(data.user);
// Use upstream ranking, icons, titles and progress bars. Hide unearned ranks.
const card = new Card([], ["-" + RANK.UNKNOWN], -1, 1, 115, 8, 0, false, false);
const svg = card.render(info, COLORS.darkhub);
if (!svg.includes("<svg") || !svg.includes("<text") || svg.includes("NaN")) {
  throw new Error("Invalid trophy output");
}
await Deno.writeTextFile("trophies.svg", svg);
