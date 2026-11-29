from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


OUT = Path(__file__).with_name("q2_analysis") / "docx_figures" / "equations"
EQUATIONS = {
    "fidelity": (
        r"$z_{ij}(d)=\mathrm{artanh}[r_{ij}(d)],\qquad "
        r"F_i(d)=\tanh\left(\frac{\sum_j w_j z_{ij}(d)}{\sum_j w_j}\right)$"
    ),
    "logistic": (
        r"$F_j(d)=L_j+\frac{U_j-L_j}"
        r"{1+\exp[k_j(d-d_{50,j})]}$"
    ),
    "behavior": (
        r"$\mathrm{logit}\,P_b(F)=\beta_0+\beta_F F"
        r"+\beta_N z[\log(1+N)]$"
    ),
    "joint": (
        r"$P_{bj}(\tau_{bj})=0.5P_b[F_j(5)],\qquad "
        r"D_{bj}=F_j^{-1}(\tau_{bj})$"
    ),
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    matplotlib.rcParams["mathtext.fontset"] = "dejavusans"
    for name, equation in EQUATIONS.items():
        figure = plt.figure(figsize=(7.0, 0.75), dpi=300)
        figure.patch.set_alpha(0)
        figure.text(
            0.5,
            0.5,
            equation,
            ha="center",
            va="center",
            fontsize=18,
            color="#111827",
        )
        figure.savefig(
            OUT / f"{name}.png",
            dpi=300,
            transparent=True,
            bbox_inches="tight",
            pad_inches=0.04,
        )
        plt.close(figure)
    print(f"Generated {len(EQUATIONS)} equation images in {OUT}")


if __name__ == "__main__":
    main()
