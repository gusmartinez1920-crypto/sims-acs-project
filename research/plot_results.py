"""
SIMS Plot Generator — Auto-generate publication-ready figures from screening results.

Reads: output/screening_results.csv
Writes: output/figures/*.png

Usage:
    python research/plot_results.py
"""

import os
import sys
import pandas as pd
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np

# ── Style configuration ──────────────────────────────────────────────
plt.rcParams.update({
    'figure.dpi': 300,
    'savefig.dpi': 300,
    'savefig.bbox': 'tight',
    'font.family': 'sans-serif',
    'font.size': 11,
    'axes.titlesize': 13,
    'axes.labelsize': 12,
    'figure.facecolor': 'white',
    'axes.facecolor': '#FAFAFA',
    'axes.grid': True,
    'grid.alpha': 0.3,
})

RISK_COLORS = {
    'Alto (Potencial Bioacumulativo)': '#E74C3C',
    'Moderado': '#F39C12',
    'Baixo (Sustentável)': '#27AE60',
}

RISK_ORDER = ['Alto (Potencial Bioacumulativo)', 'Moderado', 'Baixo (Sustentável)']


def load_data(csv_path):
    """Load and validate screening results CSV."""
    if not os.path.exists(csv_path):
        print(f"[!] Arquivo não encontrado: {csv_path}")
        sys.exit(1)

    df = pd.read_csv(csv_path)

    if len(df) < 2:
        print("[!] CSV precisa de pelo menos 2 compostos para gerar gráficos.")
        sys.exit(1)

    # Ensure numeric columns
    numeric_cols = ['LogP', 'MW (Da)', 'TPSA', 'HBD', 'HBA',
                    'Rotatable Bonds', 'Lipinski Violations',
                    'Aquatic Toxicity', 'Biodegradability', 'Sustainability Score']
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    print(f"[✓] Carregados {len(df)} compostos ({len(df.columns)} colunas) de {csv_path}")
    return df


def short_name(name, max_len=18):
    """Shorten compound names for axis labels."""
    if len(name) <= max_len:
        return name
    return name[:max_len - 2] + '…'


def plot_heatmap(df, output_dir):
    """Generate property heatmap across all compounds."""
    fig, ax = plt.subplots(figsize=(12, max(4, len(df) * 0.55)))

    # Include LCA metrics if available
    heat_cols = ['LogP', 'MW (Da)', 'TPSA']
    for extra in ['Aquatic Toxicity', 'Biodegradability', 'Sustainability Score']:
        if extra in df.columns and df[extra].notna().any():
            heat_cols.append(extra)

    props = df[heat_cols].copy()
    labels = df['Nome'].apply(short_name).tolist()

    # Normalize each column 0-1 for color mapping
    props_norm = (props - props.min()) / (props.max() - props.min() + 1e-9)

    im = ax.imshow(props_norm.values, cmap='RdYlGn_r', aspect='auto', vmin=0, vmax=1)

    ax.set_xticks(range(len(props.columns)))
    ax.set_xticklabels(props.columns, fontweight='bold')
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels)

    # Annotate with actual values
    for i in range(len(df)):
        for j, col in enumerate(props.columns):
            val = props.iloc[i, j]
            ax.text(j, i, f'{val:.1f}', ha='center', va='center',
                    fontsize=9, color='white' if props_norm.iloc[i, j] > 0.6 else 'black')

    ax.set_title('Physicochemical Property Heatmap', fontweight='bold', pad=15)
    fig.colorbar(im, ax=ax, label='Normalized Value', shrink=0.8)

    path = os.path.join(output_dir, 'property_heatmap.png')
    fig.savefig(path)
    plt.close(fig)
    print(f"  [+] {path}")
    return path


def plot_scatter(df, output_dir):
    """Generate LogP vs MW scatter plot with risk color-coding."""
    fig, ax = plt.subplots(figsize=(9, 6))

    for risk_level in RISK_ORDER:
        subset = df[df['Risco Toxicológico'] == risk_level]
        if subset.empty:
            continue
        color = RISK_COLORS.get(risk_level, '#999999')
        ax.scatter(subset['MW (Da)'], subset['LogP'],
                   c=color, label=risk_level, s=120, edgecolors='white',
                   linewidth=1.5, zorder=3, alpha=0.9)

    # Annotate each point
    for _, row in df.iterrows():
        ax.annotate(short_name(row['Nome'], 15),
                    (row['MW (Da)'], row['LogP']),
                    textcoords='offset points', xytext=(8, 5),
                    fontsize=7, alpha=0.8)

    # Reference lines
    ax.axhline(y=5.0, color='#E74C3C', linestyle='--', alpha=0.4, label='LogP = 5.0 (Bioaccumulation)')
    ax.axhline(y=3.0, color='#F39C12', linestyle='--', alpha=0.4, label='LogP = 3.0 (Moderate)')

    # Applicability domain box
    ax.axvspan(100, 600, alpha=0.05, color='green', label='AD: MW 100–600 Da')

    ax.set_xlabel('Molecular Weight (Da)', fontweight='bold')
    ax.set_ylabel('LogP (Wildman-Crippen)', fontweight='bold')
    ax.set_title('LogP vs Molecular Weight — Risk Classification', fontweight='bold')
    ax.legend(fontsize=8, loc='upper left', framealpha=0.9)

    path = os.path.join(output_dir, 'scatter_logp_mw.png')
    fig.savefig(path)
    plt.close(fig)
    print(f"  [+] {path}")
    return path


def plot_risk_distribution(df, output_dir):
    """Generate bar chart of risk level distribution."""
    fig, ax = plt.subplots(figsize=(8, 5))

    counts = df['Risco Toxicológico'].value_counts()

    # Ensure consistent order
    ordered_counts = []
    ordered_colors = []
    ordered_labels = []
    for risk in RISK_ORDER:
        if risk in counts.index:
            ordered_counts.append(counts[risk])
            ordered_colors.append(RISK_COLORS[risk])
            # Shorter labels for bar chart
            if 'Alto' in risk:
                ordered_labels.append('Alto\n(Bioacumulativo)')
            elif 'Moderado' in risk:
                ordered_labels.append('Moderado')
            else:
                ordered_labels.append('Baixo\n(Sustentável)')

    bars = ax.bar(ordered_labels, ordered_counts, color=ordered_colors,
                  edgecolor='white', linewidth=2, width=0.6)

    # Value labels on bars
    for bar, count in zip(bars, ordered_counts):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.1,
                str(count), ha='center', va='bottom', fontweight='bold', fontsize=14)

    ax.set_ylabel('Number of Compounds', fontweight='bold')
    ax.set_title('Toxicological Risk Distribution', fontweight='bold')
    ax.yaxis.set_major_locator(ticker.MaxNLocator(integer=True))
    ax.set_ylim(0, max(ordered_counts) + 1.5)

    # Percentage annotation
    total = sum(ordered_counts)
    for bar, count in zip(bars, ordered_counts):
        pct = (count / total) * 100
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() / 2,
                f'{pct:.0f}%', ha='center', va='center', fontsize=11,
                color='white', fontweight='bold')

    path = os.path.join(output_dir, 'risk_distribution.png')
    fig.savefig(path)
    plt.close(fig)
    print(f"  [+] {path}")
    return path


def plot_radar(df, output_dir):
    """Generate radar chart comparing top vs bottom compounds."""
    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(polar=True))

    # Use expanded properties if available
    properties = ['LogP', 'MW (Da)', 'TPSA']
    for extra in ['HBD', 'HBA', 'Sustainability Score']:
        if extra in df.columns and df[extra].notna().any():
            properties.append(extra)

    df_norm = df[properties].copy()
    for col in properties:
        col_min, col_max = df_norm[col].min(), df_norm[col].max()
        df_norm[col] = (df_norm[col] - col_min) / (col_max - col_min + 1e-9)

    sorted_df = df.sort_values('LogP')
    if len(df) >= 4:
        compare_idx = [sorted_df.index[0], sorted_df.index[1],
                       sorted_df.index[-2], sorted_df.index[-1]]
    else:
        compare_idx = sorted_df.index.tolist()

    angles = np.linspace(0, 2 * np.pi, len(properties), endpoint=False).tolist()
    angles += angles[:1]

    colors = ['#27AE60', '#2ECC71', '#E74C3C', '#C0392B']

    for i, idx in enumerate(compare_idx):
        values = df_norm.loc[idx, properties].tolist()
        values += values[:1]
        name = short_name(df.loc[idx, 'Nome'], 20)
        color = colors[i % len(colors)]
        ax.plot(angles, values, 'o-', linewidth=2, label=name, color=color)
        ax.fill(angles, values, alpha=0.1, color=color)

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels([p.replace(' ', '\n') if len(p) > 8 else p for p in properties],
                       fontweight='bold', fontsize=9)
    ax.set_title('Compound Property Comparison (Radar)', fontweight='bold', pad=20)
    ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1), fontsize=9)

    path = os.path.join(output_dir, 'radar_comparison.png')
    fig.savefig(path)
    plt.close(fig)
    print(f"  [+] {path}")
    return path


def plot_sustainability(df, output_dir):
    """Generate horizontal bar chart of sustainability scores."""
    if 'Sustainability Score' not in df.columns or df['Sustainability Score'].isna().all():
        print("  [~] Sustainability Score column not found, skipping.")
        return None

    fig, ax = plt.subplots(figsize=(10, max(4, len(df) * 0.5)))

    sorted_df = df.sort_values('Sustainability Score', ascending=True)
    names = sorted_df['Nome'].apply(short_name).tolist()
    scores = sorted_df['Sustainability Score'].tolist()

    # Color by score range
    bar_colors = ['#27AE60' if s >= 60 else '#F39C12' if s >= 40 else '#E74C3C' for s in scores]

    bars = ax.barh(names, scores, color=bar_colors, edgecolor='white', linewidth=1.5, height=0.6)

    for bar, score in zip(bars, scores):
        ax.text(bar.get_width() + 1, bar.get_y() + bar.get_height() / 2,
                f'{score:.0f}', va='center', fontweight='bold', fontsize=10)

    ax.set_xlabel('Sustainability Score (0-100)', fontweight='bold')
    ax.set_title('Surrogate LCA — Sustainability Ranking', fontweight='bold')
    ax.set_xlim(0, 105)
    ax.axvline(x=60, color='#27AE60', linestyle='--', alpha=0.3, label='Good (≥60)')
    ax.axvline(x=40, color='#F39C12', linestyle='--', alpha=0.3, label='Moderate (≥40)')
    ax.legend(fontsize=8)

    path = os.path.join(output_dir, 'sustainability_ranking.png')
    fig.savefig(path)
    plt.close(fig)
    print(f"  [+] {path}")
    return path


def main():
    csv_path = os.path.join('output', 'screening_results.csv')
    figures_dir = os.path.join('output', 'figures')
    os.makedirs(figures_dir, exist_ok=True)

    print("\n" + "=" * 50)
    print("  SIMS — Auto-generating publication figures")
    print("=" * 50)

    df = load_data(csv_path)

    plot_heatmap(df, figures_dir)
    plot_scatter(df, figures_dir)
    plot_risk_distribution(df, figures_dir)
    plot_radar(df, figures_dir)
    plot_sustainability(df, figures_dir)

    n_figs = len([f for f in os.listdir(figures_dir) if f.endswith('.png')])
    print(f"\n[✓] {n_figs} figures saved to {figures_dir}/")
    print("    Ready for LaTeX: \\includegraphics{figures/...}")


if __name__ == "__main__":
    main()
