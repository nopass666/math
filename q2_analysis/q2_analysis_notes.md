# Q2 model comparison

Global selected model: logistic4

## Global model ranking

 global_rank             model  n_parameters    sum_aicc  sum_observation_aicc  mean_aicc_rank  mean_r2   min_r2  mean_loo_rmse  max_loo_rmse  mean_observation_rmse  max_monotonic_violation  all_boundaries_ok
         1.0         logistic4             4  -69.678016         -30258.312908        9.000000 0.978032 0.958293       0.062661      0.088320               0.075302                      0.0               True
         2.0             hill4             4  -69.504747         -30230.518386       10.333333 0.977412 0.958293       0.062841      0.106366               0.075462                      0.0               True
         3.0  logistic3_upper1             3 -103.092859         -29591.138878        2.333333 0.952130 0.884904       0.063988      0.121338               0.079751                      0.0               True
         4.0  logistic3_anchor             3 -103.092859         -29591.138878        2.666667 0.952130 0.884904       0.063988      0.121338               0.079751                      0.0               True
         5.0          weibull4             4  -69.672068         -30235.626330        9.333333 0.977519 0.958293       0.064306      0.087293               0.075430                      0.0               True
         6.0         gompertz4             4  -67.240493         -30218.354358        9.666667 0.977279 0.958293       0.081961      0.110407               0.075593                      0.0               True
         7.0              exp2             2 -105.963630         -28276.350095        1.666667 0.902507 0.792156       0.089942      0.137916               0.089265                      0.0               True
         8.0        exp3_floor             3  -84.963630         -28270.331562        5.333333 0.902507 0.792156       0.089942      0.137916               0.089265                      0.0               True
         9.0       exp1_anchor             1  -88.367960         -24240.031400        4.666667 0.602596 0.101903       0.111053      0.159703               0.128464                      0.0               True
        10.0   weibull3_upper1             3  -67.369047         -26282.545815       11.666667 0.798570 0.589435       0.132554      0.176630               0.106183                      0.0               True
        11.0   weibull3_anchor             3  -65.681733         -26072.629640       13.000000 0.787493 0.572249       0.136395      0.178490               0.108083                      0.0               True
        12.0      hill3_upper1             3  -61.755171         -25567.240268       14.333333 0.764785 0.554046       0.143747      0.176141               0.112644                      0.0               True
        13.0      hill3_anchor             3  -60.360917         -25360.604548       15.333333 0.752995 0.537067       0.147448      0.177816               0.114624                      0.0               True
        14.0     power1_anchor             1  -75.316569         -21927.749297        8.000000 0.533075 0.436621       0.171357      0.189983               0.153992                      0.0               True
        15.0            power2             2  -66.068925         -22644.551527       11.000000 0.588945 0.437559       0.178223      0.192788               0.144237                      0.0               True
        16.0 exp2_floor_anchor             2  -76.934958         -24393.274094        8.000000 0.615091 0.129204       0.179735      0.244067               0.126769                      0.0               True
        17.0  gompertz3_anchor             3  -52.953334         -23933.901839       16.666667 0.583104 0.077052       0.195197      0.264023               0.131490                      0.0               True

## Best AICc model within each call type

call_type            model       aicc       r2  loo_rmse
     flat             exp2 -42.355663 0.986192  0.040389
      mod logistic3_upper1 -34.653918 0.977329  0.039297
       tv             exp2 -29.928284 0.792156  0.137916

## Selected-model distance estimates

call_type     model  threshold  distance_m     ci_low    ci_high  n_bootstrap_fits  n_upper_censored  ci_high_censored  right_censored
     flat logistic4        0.5      92.455  33.122250 132.673625               280                 0             False           False
     flat logistic4        0.6      70.900  31.918625 110.468125               280                 0             False           False
     flat logistic4        0.7      48.875  19.366125  83.339625               272                 0             False           False
      mod logistic4        0.5     144.645 105.064750 233.391125               300                 0             False           False
      mod logistic4        0.6     121.025  78.791250 229.094625               300                 0             False           False
      mod logistic4        0.7      93.585  50.686125 225.364625               300                 0             False           False
       tv logistic4        0.5     131.765 130.101000 256.000000               290                63              True           False
       tv logistic4        0.6     129.855 127.472125 256.000000               290                63              True           False
       tv logistic4        0.7     127.165  69.600000 256.000000               269                54              True           False

## Pairwise ranking

 threshold comparison  median_difference_m    ci_low_m  ci_high_m  probability_left_greater  n_left  n_right
       0.5     tv-mod              26.4200  -77.835000   139.4350                  0.734678     290      300
       0.5    tv-flat              87.5025    4.839625   195.5300                  0.984926     290      280
       0.5   mod-flat              54.1425  -12.245375   154.8800                  0.952619     300      280
       0.6     tv-mod              30.5750  -78.135375   162.8950                  0.790034     290      300
       0.6    tv-flat              84.1225   24.179875   211.5650                  0.988251     290      280
       0.6   mod-flat              54.6850  -13.820000   159.8050                  0.948548     300      280
       0.7     tv-mod              31.3400 -101.807875   188.5400                  0.728030     269      300
       0.7    tv-flat              78.5350   -5.384125   228.1400                  0.971149     269      272
       0.7   mod-flat              54.6925  -18.915000   173.2405                  0.918676     300      272

The comparison uses equal-weight Fisher-z composite fidelity.
Distance models are fitted to seven distance-level means with weights
proportional to the number of valid replicate observations.
AICc and leave-one-distance-out RMSE are selection diagnostics, not
formal significance tests for correlated bootstrap observations.
The final selection requires minimum R2 >= 0.94 and maximum
leave-one-distance-out RMSE <= 0.10. Among models within 0.005
of the best mean LOO RMSE, observation-level AICc breaks the tie.