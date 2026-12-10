# CNN results on the frozen validation split (field test not scored yet)

## Provenance

The authoritative numbers in this note come from the executed notebooks 03_cnn_colour.ipynb and 04_cnn_segmented.ipynb, run top to bottom on the ETF L40S server on 10 December 2026 (torch 2.7.1+cu128, torchvision 0.22.1+cu128). Both models are ResNet18 with the IMAGENET1K_V1 weights pinned by enum name, a replaced 10-class head, 224 by 224 inputs, batch size 32, and seed 42. Training ran a 4-epoch head-only phase followed by fine-tuning for up to 12 epochs with early stopping after 3 non-improving epochs. The checkpoint with the best validation macro-F1 across both phases was kept and reloaded from disk for evaluation. Color best epoch was 12 overall with 30 validation errors. Segmented best epoch was 7 overall with 79 validation errors. The comparison notebook 05_cnn_comparison.ipynb produced the bootstrap intervals and paired analyses below from the saved artifacts of these two runs.

An earlier pair of script runs on 9 December 2026 gave color 0.9818 and segmented 0.9779 with a color-minus-segmented interval that included 0. Those runs are superseded by the notebook runs above. The gap between the two run pairs is run-to-run training variance on identical data and protocol, so the final report should present the notebook runs as the submitted results and mention this variance honestly instead of claiming a proven variant superiority from one pair of checkpoints alone.

## Validation scores

All scores use macro-F1 over the 9 validation classes (mosaic virus is train-only), on the same 3,332 validation rows.

| Model | Macro-F1 | Wrong of 3,332 |
|---|---:|---:|
| B0 majority class | 0.0541 | 2,261 |
| B1 HOG + HSV + linear SVM | 0.7263 | 747 |
| CNN color | 0.9884 | 30 |
| CNN segmented | 0.9706 | 79 |

Paired intervals from the comparison notebook (seed 42) give color minus B1 = 0.2621 with 95% interval [0.2464, 0.2798] by row bootstrap, and segmented minus B1 = 0.2443 with 95% interval [0.2279, 0.2603] by row bootstrap. Both exclude 0, so both CNNs beat B1 by the project win rule. Color minus segmented is 0.0178 with a leaf-group bootstrap 95% interval of [0.0105, 0.0258] over 2,000 replicates. That interval excludes 0 for this checkpoint pair, and the exact McNemar test on discordant photos (65 color-only correct against 16 segmented-only correct) gives p below 0.001. Given the earlier script pair showed no significant difference, the robust claim is that both variants clearly beat B1, while the color-versus-segmented gap is small and run-dependent.

The weakest classes are tomato early blight and tomato late blight in both variants. Color has its lowest F1 on tomato early blight (0.9677), tomato late blight (0.9727), and potato late blight (0.9848). Segmented has its lowest F1 on tomato early blight (0.9100), tomato late blight (0.9387), and tomato leaf mold (0.9681). Error overlap between the variants is 14 photos wrong in both, 65 wrong only in segmented, and 16 wrong only in color.

## Leakage audit for the 0.97 gate

Color landed above 0.97, which the project plan treats as a leakage suspicion gate. The audit found no split leakage. Split groups overlap zero times between train and validation (2,480 distinct group identifiers in training and 882 in validation; the class-scoped training count is 2,482 because two identifiers each occur in two classes, giving the 3,364 class-scoped groups used elsewhere). All 30 reviewed same-leaf photo pairs from the duplicate review stay on one side of the split. Prediction rows, order, and true labels match the B1 file exactly, and the comparison notebook recomputed the headline scores from the saved predictions. The B1 metric assert inside the training code also passed (0.7263). The high validation scores therefore reflect laboratory regularity and shared capture conditions, not a split defect. Validation success is in-domain evidence only, and the field score is expected to be far lower.

## Abstention (uncertain option)

Thresholds were re-derived from the notebook-run predictions with the frozen split-half protocol: a grouped calibration half of validation (1,668 rows) at 80 percent coverage, evaluated unchanged on the other grouped half (1,664 rows), with zero shared groups between halves. The frozen thresholds are 0.999750 for color and 0.998127 for segmented, saved in data/processed/09_cnn_abstention_thresholds.csv. The split-half derivation was computed from the saved notebook validation predictions in data/processed/09_cnn_colour_validation_predictions.csv and data/processed/09_cnn_segmented_validation_predictions.csv. The grouped half assignment and derivation output must be archived with the final report so that the coverage and selective figures in this section can be reproduced exactly. On the evaluation half, coverage is 0.8425 for color and 0.7903 for segmented. Selective macro-F1 on answered rows is 1.0000 with selective error rate 0.0 for color, and 0.9989 with selective error rate 0.0008 for segmented. The all-images score that counts an abstention as wrong is 0.8877 for color and 0.8321 for segmented.

Per-class coverage is uneven. Segmented answers only 27.0 percent of tomato early blight evaluation photos and 54.7 percent of tomato late blight photos, while answering 93.8 percent of tomato yellow leaf curl virus photos. Color answers 63.0 percent of tomato early blight and 67.9 percent of tomato late blight evaluation photos as its lowest classes. The thresholds sit almost at 1.0 because laboratory confidences are saturated. On field photos the same frozen thresholds will very likely abstain on most photos. That coverage collapse would be a domain-shift finding, and the thresholds must not be recalibrated on the field test.

## Grad-CAM

Explainability uses Captum 0.9.0 LayerGradCam on the last residual block (layer4[-1]) of each notebook checkpoint, explaining the predicted class. The grad-cam package was not used because it was not installed on the server and pulls a GUI OpenCV dependency, while Captum needs no OpenCV and its API is stable on the server torch version. Panels were selected by fixed rules before inspection: a live panel with the first correct example of each class plus the 3 highest-confidence errors, full correct panels (median-confidence and highest-confidence correct example per class), and failure panels (highest-confidence wrong and lowest-confidence correct per class). Panel PNG files are saved by the notebooks in output/color/ and output/segmented/ and are embedded in the executed notebooks. The two checkpoint files are models/resnet18_colour_best.pth and models/resnet18_segmented_best.pth. The earlier script-run panels in output/gradcam/ come from the superseded 9 December checkpoints and must not be used for the final report.

The border-activation ratio is the share of positive heatmap mass in the outer 20 percent strip of the 224 by 224 input, computed over all 3,332 validation photos per variant. Color has an overall ratio of 0.4892 (correct 0.4891, wrong 0.5036). Segmented has an overall ratio of 0.4203 (correct 0.4200, wrong 0.4327). Paired by photo, the mean segmented-minus-color delta is -0.0689, the median delta is -0.0613, and the segmented ratio is lower on 87.4 percent of photos. The lower segmented ratio is consistent with the segmented model relying less on peripheral image areas on laboratory validation photos. Heatmaps come from a coarse 7 by 7 feature grid before upsampling, so they suggest where the model looks and cannot prove pixel-level lesion localisation or background reliance by themselves.

## Run log and next step

Completed runs are the server smoke test, the two script trainings of 9 December (superseded), the two notebook trainings of 10 December, the comparison notebook execution, and the Grad-CAM computations inside the notebooks. The closed PlantDoc test set has not been scored in any of these runs. The next step is the gated one-time field scoring after the 21 December feedback point, using the frozen GrabCut settings, a cached B1 pipeline retrained and assert-checked at scoring time, the notebook checkpoints, and the thresholds file data/processed/09_cnn_abstention_thresholds.csv.
