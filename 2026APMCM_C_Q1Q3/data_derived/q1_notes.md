Method: median+IQR for 108 calls (flat 44/mod 40/tv 24); Kruskal-Wallis overall + Mann-Whitney pairwise with Cliff's delta, BH-FDR; LOOCV RF(n=500) and LDA over 3 feature sets.
Key: RF LOOCV accuracy rises from 0.472 (continuous only) to 0.926 (+F02/pulse missingness flags), confirming missingness-as-feature (MNAR).
Kept rule: FDR-significant (BH p<0.05) AND RF importance rank top-3. Kept: has_F02, PulseRate, Fpeak.
Structural features marked 'not tested' (KW undefined due to structural missingness) and kept on importance alone: has_F02 = F02 missingness is a two-voice marker (absent in all flat+mod, never imputed); PulseRate = flat group n=0 so no three-group test is possible, only mod-vs-tv Mann-Whitney was run (p=0.278, n.s.).
Known issue: PulseRate median-imputed only in S3 as a reference. Dunn post-hoc not separately reported (Mann-Whitney pairwise serves as post-hoc).
