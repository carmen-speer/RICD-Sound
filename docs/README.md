# RICD manuscript — Sound

This folder holds the frozen RICD 18.3 manuscript used by Sound, the fisheries tracker and RICD's first non-human tracker domain. The same release is held in [Tell's docs folder](https://github.com/carmen-speer/RICD-Tell/tree/main/docs). These are the domain-independent theory documents, not a separate fisheries-specific version of RICD.

## Contents

- **RICD 18.3 Spine** ([Word](<RICD 18.3 Spine.docx>), [LaTeX](<RICD 18.3 Spine.tex>)) — the foundational axioms and core theory.
- **RICD 18.3 Catalog of Mechanisms** ([Word](<RICD 18.3 Catalog.docx>), [LaTeX](<RICD 18.3 Catalog.tex>)) — the mechanisms, edge cases and fixes for diagnosing trackers and constructing narrowly targeted instruments.

The two documents share section numbers and each opens with How to Read RICD. The general collapse-causal tracker (C-CT) uses the Spine alone, with about five to eight free parameters. Catalog mechanisms are off by default and are not estimated together. The manuscripts distinguish tested findings from formalized but untested hypotheses.

## How the manuscript relates to Sound

Sound investigates whether feedback divergence can be measured in fish stocks and their coupled fisheries using historical assessments, later revisions and candidate meta-channel readings. Channel selection and outcome definitions are to be established under registered protocols, rather than assumed from the theory. The initial field check is complete; empirical tracker performance has not yet been established.

For Sound's candidate readings, planned tests and data citation, see the [main repository README](../README.md). For the first empirical tracker and its results, see [RICD-Tell](https://github.com/carmen-speer/RICD-Tell). The general [guide to building a C-CT tracker](https://github.com/carmen-speer/RICD-Tell/blob/main/reports/Building%20a%20C-CT%20Tracker%20in%20Your%20Domain.pdf) and [RICD user guides](https://github.com/carmen-speer/RICD-Tell/tree/main/how_to_use_ricd) are also maintained in Tell.

Both repositories should carry the same frozen manuscript release. Sound's domain-specific implementation and evidence are distinct from the theory itself.
