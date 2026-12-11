# CIFAR-10 results

| Model | Parameters | Best epoch | Validation accuracy | Test loss | Test accuracy |
| --- | ---: | ---: | ---: | ---: | ---: |
| baseline | 39,586 | 10 | 68.26% | 0.9173 | 67.30% |
| residual | 113,570 | 10 | 80.50% | 0.5888 | 79.46% |

Residual minus baseline test accuracy: +12.16 percentage points.

Both models used the same split, seed, augmentation, and training schedule. The reported test metrics come from the checkpoint with the highest validation accuracy for each model. This comparison covers one seed.
