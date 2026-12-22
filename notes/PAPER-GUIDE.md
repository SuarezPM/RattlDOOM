# How we write the paper (researched 2026-12-22 with Exa)

| Rule | Source | In our draft |
|---|---|---|
| Open with a concrete problem or example, not background; state contributions on page 1; each must be refutable and point to its evidence; no "the rest of this paper is organised as" | Peyton Jones, *How to write a great research paper*; Dreyer, PLMW 2020 | The blast radius opens §1; four contributions with section references |
| "As strong a claim as possible, but no stronger"; every point falsifiable | Pierce, *Imagining the Reader*, PLMW 2023 | Counts scoped to what was run; "we know of no", never "first" |
| One paragraph, one point, stated at its start; sentences go from old to new information | Dreyer 2020; Williams, *Style* | Rewritten paragraph by paragraph |
| Related work after the results; compare, don't list; be fair | Dreyer 2020 | §7, four groups, each with what differs |
| An experience report argues a clear thesis with evidence; specifics beat generalities; describe the context so readers can judge relevance; need not be novel | ICFP 2027 call | Thesis in the title; Table 2 is the evidence |
| Scope claims explicitly; name the threats that matter, not token ones; relevant baselines and metrics; report variation; say what was tuned on what | SIGPLAN Empirical Evaluation Checklist | Seeds chosen after the fixes are reported apart; common-mode threat named |
| Chain of evidence from observation to finding | ACM SIGSOFT Empirical Standards | claims.jsonl, run ids, appendix A |
| AI used in the research (code, proofs, tests, data, analysis) must be described in detail in the methods; AI help with the writing no longer has to be disclosed; AI is never an author; every named author answers for all content; ACM may reject or retract | ACM Policy on Authorship, 2026-05-14 | §6 "AI use" |
| ICFP asks for an identifiable "AI Use" section inside the page limit; FM 2027 for a note before the references that also covers writing | ICFP 2027 and FM 2027 calls | §6 covers both |
| References must be real and right: check each one | ACM policy; arXiv moderation page | All checked against Crossref or arXiv on 2026-12-22 |
| Prose that is "verbose and formulaic" can be rejected for that alone | OOPSLA 2027 review criteria | Short sentences, no inflated words, no closing summaries |
| Artifact: archived copy with a DOI, README, and a list that maps each claim to the command that checks it | ACM badging v1.1; POPL 2026 artifact evaluation | Appendix A; the Zenodo record waits for the owner |

## Where it could go (deadlines read on the official pages, 2026-12-22)

| Venue | Deadline | Fit |
|---|---|---|
| NASA Formal Methods 2027, case study | abstract 4 Jan, paper 11 Jan 2027 | 8 pages LNCS; "complete applications of formal methods to real systems with publicly-available artifacts"; very soon |
| ICFP 2027, experience report | 25 Feb 2027 | 12 pages; must be relevant to functional programming (AnTT proofs are, the game code is not); double-blind |
| FM 2027, case study paper | abstract 8 Apr, paper 15 Apr 2027 | 15 pages LNCS; "formal methods to significant, real-world problems"; single-blind; best fit |
| arXiv | any time | Since 2026-01-21 a new submitter needs an institutional address *and* an earlier paper in the area, or a personal endorsement from an established author; two submissions a month since 2026-10-01 |
