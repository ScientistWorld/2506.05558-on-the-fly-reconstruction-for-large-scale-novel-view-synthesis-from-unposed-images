# Experiments

## mipnerf360_unposed_nvs

Establishes how well a method renders views it never received as input, on three real MipNeRF360 scenes captured as ordered photo sequences, when no camera poses or intrinsics are provided. One frame in eight is held out of each sequence; the method receives the remaining frames unposed plus the relative placement of each held-out camera, and its renders are compared with the held-out photographs by PSNR (primary), SSIM and LPIPS, averaged over the three scenes. The hidden test uses half of the held-out views; the other half is the visible train slice. Because the cameras of the input sequence are not given, the score reflects both how well the input cameras are recovered and how faithful the reconstructed scene is.
