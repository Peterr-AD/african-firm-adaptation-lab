// Written by `python -m src.site.build`. Do not edit by hand.
// Every number the page shows from the study, with its table and its seed.
const DATA = {
  // app/data/bar_gains.csv, seed 12110: random links, K = 4, 4 options, noise 0.10, in points
  fresh: { "0.0": 5.61, "0.5": 3.34, "0.8": 1.34 }, clear: 4.88,
  // app/data/bar_who_searches.csv, seed 12110, suitable thresholds: head office, units, neither, conditions
  search: { none: [0, 191, 1, 192], few: [24, 37, 3, 64], many: [352, 23, 9, 384] },
  // app/data/bar_who_decides.csv, seed 12110, 800 settings: how often each design is best
  decide: {
    none: { human_only: 25, ai_only: 0, ai_advisory: 189, ai_authority: 0, human_contestation: 8, hybrid_voting: 106, shortlist_always: 22, advisory_recheck: 117, human_recheck: 13, voting_recheck: 320 },
    tuned: { human_only: 34, ai_only: 0, ai_advisory: 287, ai_authority: 0, human_contestation: 0, hybrid_voting: 110, shortlist_always: 286, advisory_recheck: 43, human_recheck: 3, voting_recheck: 37 }
  },
  // app/data/bar_advice_or_joint.csv, seed 12110: lead of advice in points, with its 95% interval
  advice: {
    none: [[1.19, 1.06, 1.32], [0.83, 0.71, 0.96], [0.22, 0.11, 0.33], [-0.35, -0.49, -0.2], [-0.91, -1.02, -0.81]],
    tuned: [[1.19, 1.06, 1.32], [0.86, 0.73, 0.98], [0.33, 0.25, 0.42], [-0.04, -0.12, 0.04], [-0.35, -0.41, -0.29]]
  },
  // data/processed/institutional_index.csv (no seed): infrastructure, finance, digital, friction, turbulence
  countries: [["Ethiopia", 0.66, 0.88, 1.0, 0.56, 0.88], ["Ghana", 0.21, 0.58, 0.32, 0.38, 0.1], ["Kenya", 0.27, 0.34, 0.44, 0.88, 0.49], ["Nigeria", 0.91, 0.71, 0.8, 0.75, 0.97], ["Rwanda", 0.25, 0.55, 0.75, 0.09, 0.0], ["Senegal", 0.42, 0.64, 0.49, 0.36, 0.12], ["South Africa", 0.32, 0.3, 0.0, 0.2, 0.28], ["Tanzania", 0.58, 0.75, 0.7, 0.49, 0.39]],
  // reports/tables/all_settings.csv (seeds 12110, 12111), objections.csv (14110, 14111),
  // equal_looks.csv (15110, 15111): predictions written without a prototype
  held: 6, failed: 8,
  // reports/tables/site_game.csv, seeds 1 to 3000: average end of the game (src/site/play_games.js)
  game: { games: 3000, any: 79.7, clear: 82.6 }
};
