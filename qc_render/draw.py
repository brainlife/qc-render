"""Face-safe figures: three axial cuts over three coronal cuts, optionally with outlines on top."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import nibabel as nib  # noqa: E402
from nilearn import image, plotting  # noqa: E402

from .faceguard import safe_cuts  # noqa: E402


def cut_figure(img: nib.Nifti1Image, title: str, outlines: list[tuple[nib.Nifti1Image, str]] = ()):
    """`outlines`: (mask image, color) pairs, resampled onto `img` (nearest) and drawn at level 0.5."""
    cuts = safe_cuts(img)
    fig = plt.figure(figsize=(9, 4.6), facecolor="black")
    top, bottom = fig.add_axes([0, 0.5, 1, 0.45]), fig.add_axes([0, 0.02, 1, 0.45])
    for ax, mode, coords in ((top, "z", cuts["z"]), (bottom, "y", cuts["y"])):
        d = plotting.plot_anat(img, display_mode=mode, cut_coords=coords, axes=ax, figure=fig, draw_cross=False,
                               annotate=True, dim=-0.3)
        for mask, color in outlines:
            d.add_contours(image.resample_to_img(mask, img, interpolation="nearest", force_resample=True,
                                                 copy_header=True), levels=[0.5], colors=color, linewidths=0.8)
    fig.suptitle(title, color="white", fontsize=11, y=0.995)
    return fig
