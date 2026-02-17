import csv
import os
import configparser
from datetime import datetime


def load_journal_rules(rules_path):
    """Load journal rules from input/journal_rules.txt."""
    rules = configparser.ConfigParser()
    rules.optionxform = str  # Preserve case

    if not os.path.exists(rules_path):
        print(f"[!] journal_rules.txt não encontrado: {rules_path}")
        print("    Usando configurações padrão (achemso).")
        return None

    rules.read(rules_path, encoding='utf-8')
    print(f"[✓] Regras carregadas: {rules.get('journal', 'name', fallback='Unknown')}")
    return rules


def load_project_metadata(project_path):
    """Load project metadata from input/project.txt."""
    metadata = {
        'title': 'Untitled Project',
        'case_study': '',
        'journal': ''
    }
    if not os.path.exists(project_path):
        return metadata

    with open(project_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line.startswith('Title:'):
                metadata['title'] = line.replace('Title:', '').strip().rstrip('.')
            elif line.startswith('Case Study:'):
                metadata['case_study'] = line.replace('Case Study:', '').strip()
            elif line.startswith('Journal Target:'):
                metadata['journal'] = line.replace('Journal Target:', '').strip()

    return metadata


def csv_to_latex_table(csv_path, rules=None):
    """Convert screening_results.csv to a LaTeX tabular environment."""
    if not os.path.exists(csv_path):
        print(f"[!] Arquivo não encontrado: {csv_path}")
        return None

    with open(csv_path, mode='r', encoding='utf-8') as f:
        reader = csv.reader(f)
        rows = list(reader)

    if len(rows) < 2:
        print("[!] CSV vazio ou sem dados.")
        return None

    header = rows[0]
    data = rows[1:]

    # Use booktabs if journal rules say so
    use_booktabs = False
    if rules and rules.has_option('tables', 'style'):
        use_booktabs = rules.get('tables', 'style') == 'booktabs'

    n_cols = len(header)

    lines = []
    lines.append(r'\begin{table}[htbp]')
    lines.append(r'\centering')
    lines.append(r'\caption{Screening results for candidate compounds using QSAR-based toxicological prediction.}')
    lines.append(r'\label{tab:screening_results}')

    if use_booktabs:
        lines.append(f'\\begin{{tabular}}{{{"c" * n_cols}}}')
        lines.append(r'\toprule')
    else:
        col_spec = '|' + '|'.join(['c'] * n_cols) + '|'
        lines.append(f'\\begin{{tabular}}{{{col_spec}}}')
        lines.append(r'\hline')

    latex_header = [h.replace('_', r'\_').replace('%', r'\%') for h in header]
    lines.append(' & '.join(f'\\textbf{{{h}}}' for h in latex_header) + r' \\')

    if use_booktabs:
        lines.append(r'\midrule')
    else:
        lines.append(r'\hline')

    for row in data:
        escaped = [cell.replace('_', r'\_').replace('%', r'\%').replace('&', r'\&') for cell in row]
        lines.append(' & '.join(escaped) + r' \\')

    if use_booktabs:
        lines.append(r'\bottomrule')
    else:
        lines.append(r'\hline')

    lines.append(r'\end{tabular}')
    lines.append(r'\end{table}')

    return '\n'.join(lines)


def generate_figure_stub(image_path, caption, label):
    """Generate a LaTeX figure environment stub."""
    lines = []
    lines.append(r'\begin{figure}[htbp]')
    lines.append(r'\centering')
    lines.append(f'\\includegraphics[width=0.8\\textwidth]{{{image_path}}}')
    lines.append(f'\\caption{{{caption}}}')
    lines.append(f'\\label{{fig:{label}}}')
    lines.append(r'\end{figure}')
    return '\n'.join(lines)


def validate_output(rules):
    """Print validation checklist based on journal rules."""
    if rules is None:
        return

    print("\n" + "=" * 60)
    print("  CHECKLIST — Journal Rules Validation")
    print("=" * 60)

    # Structure
    if rules.has_option('structure', 'sections'):
        sections = rules.get('structure', 'sections')
        print(f"\n[STRUCTURE] Required sections:")
        for s in sections.split(','):
            print(f"  [ ] {s.strip()}")

    # Abstract
    if rules.has_section('abstract'):
        fmt = rules.get('abstract', 'format', fallback='')
        must = rules.get('abstract', 'must_contain', fallback='')
        print(f"\n[ABSTRACT] Format: {fmt}")
        if must:
            print(f"  Must contain: {must}")

    # Results + Discussion
    if rules.has_section('results_discussion'):
        combined = rules.get('results_discussion', 'combined', fallback='false')
        if combined == 'true':
            print("\n[RESULTS] ⚠ Results and Discussion must be COMBINED (not separate)")
        if rules.has_option('results_discussion', 'comparisons'):
            print("  [ ] Include comparison table (your model vs state of the art)")
        if rules.has_option('results_discussion', 'mechanistic_interpretation'):
            print("  [ ] Include mechanistic interpretation (explain WHY)")

    # Conclusions
    if rules.has_section('conclusions'):
        must = rules.get('conclusions', 'must_include', fallback='')
        if must:
            print(f"\n[CONCLUSIONS] Must include: {must}")

    # Figures
    if rules.has_section('figures'):
        dpi = rules.get('figures', 'min_dpi', fallback='300')
        print(f"\n[FIGURES] Minimum DPI: {dpi}")
        rec = rules.get('figures', 'recommended', fallback='')
        if rec:
            print(f"  Recommended types: {rec}")

    # References
    if rules.has_section('references'):
        min_refs = rules.get('references', 'min_count', fallback='?')
        print(f"\n[REFERENCES] Minimum count: {min_refs}")
        must_cite = rules.get('references', 'must_cite', fallback='')
        if must_cite:
            print(f"  Must cite: {must_cite}")

    # Data availability
    if rules.has_section('data_availability'):
        req = rules.get('data_availability', 'required', fallback='false')
        if req == 'true':
            print("\n[DATA] ⚠ Data availability statement REQUIRED")
            mention = rules.get('data_availability', 'mention_in', fallback='')
            if mention:
                print(f"  Mention in: {mention}")

    print("\n" + "=" * 60)


def generate_latex_document(csv_path, output_path, project_path, rules_path):
    """Generate a complete LaTeX file from screening results, project metadata, and journal rules."""

    rules = load_journal_rules(rules_path)
    meta = load_project_metadata(project_path)

    table = csv_to_latex_table(csv_path, rules)
    if table is None:
        return

    # Get LaTeX config from rules
    if rules and rules.has_section('journal'):
        latex_class = rules.get('journal', 'latex_class', fallback='achemso')
        latex_options = rules.get('journal', 'latex_options', fallback='journal=ascecg,manuscript=article')
        bib_style = rules.get('journal', 'citation_style', fallback='achemso')
    else:
        latex_class = 'achemso'
        latex_options = 'journal=ascecg,manuscript=article'
        bib_style = 'achemso'

    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M')

    # Check if Results+Discussion should be combined
    combined = True
    if rules and rules.has_option('results_discussion', 'combined'):
        combined = rules.get('results_discussion', 'combined') == 'true'

    results_section = 'Results and Discussion' if combined else 'Results'

    # Build figure stubs
    fig_heatmap = generate_figure_stub(
        'figures/property_heatmap.png',
        'Heatmap of physicochemical properties for screened compounds.',
        'heatmap'
    )
    fig_scatter = generate_figure_stub(
        'figures/scatter_results.png',
        'LogP vs. Molecular Weight scatter plot for candidate compounds.',
        'scatter'
    )
    fig_tox = generate_figure_stub(
        'figures/toxicology_chart.png',
        'Toxicological risk classification distribution.',
        'toxchart'
    )

    doc = f"""\\documentclass[{latex_options}]{{{latex_class}}}

\\usepackage[utf8]{{inputenc}}
\\usepackage{{graphicx}}
\\usepackage{{booktabs}}
\\usepackage{{siunitx}}

\\title{{{meta['title']}}}

\\author{{S. Martinez}}
\\affiliation{{Universidade --- Programa de Pós-Graduação}}

% Auto-generated from SIMS pipeline on {timestamp}
% Case Study: {meta['case_study']}
% Journal: {meta['journal']}

\\begin{{document}}

\\begin{{abstract}}
% TODO: Write single-paragraph abstract containing:
% 1. Context (1 sentence)
% 2. Methodology
% 3. Quantitative results (LogP ranges, MW, risk classification)
% 4. Sustainability impact
This work presents an in silico screening framework using QSAR-based
predictive toxicology implemented as a microservices architecture.
The pipeline integrates PubChem data curation, RDKit molecular descriptor
calculation, and threshold-based risk classification to evaluate candidate
green materials.
\\end{{abstract}}

\\section{{Introduction}}
% TODO: Funnel format
% 1. Global/regulatory problem (EPA, REACH, Kigali)
% 2. Limitations of current methods
% 3. Proposed solution and objective

\\section{{Methods}}
% TODO: Technical and reproducible
% - Data curation (PubChem, SMILES normalization)
% - Software (RDKit, Docker microservices)
% - Validation metrics

\\section{{{results_section}}}

{table}

% === Figure stubs (replace with actual figures from output/figures/) ===

{fig_heatmap}

{fig_scatter}

{fig_tox}

% TODO: Interpret each result immediately after presenting it
% TODO: Compare with state of the art (add comparison table)
% TODO: Mechanistic interpretation (explain WHY descriptors matter)

\\section{{Conclusions}}
% TODO: Main findings + sustainability connection + limitations + tool availability

\\section*{{Associated Content}}
% Supporting Information available at [URL].
% Source code: https://github.com/[your-repo]

\\bibliography{{../input/references}}
\\bibliographystyle{{{bib_style}}}

\\end{{document}}
"""

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, mode='w', encoding='utf-8') as f:
        f.write(doc)

    print(f"\n[✓] LaTeX gerado com sucesso: {output_path}")
    print(f"    → Título: {meta['title']}")
    print(f"    → Journal: {meta['journal']}")
    print(f"    → Tabela com dados de: {csv_path}")
    print(f"    → Para compilar: pdflatex {output_path}")

    # Show validation checklist
    validate_output(rules)


if __name__ == "__main__":
    # All paths relative to project root
    project_file = os.path.join('input', 'project.txt')
    rules_file = os.path.join('input', 'journal_rules.txt')
    csv_input = os.path.join('output', 'screening_results.csv')
    tex_output = os.path.join('output', 'screening_report.tex')

    generate_latex_document(csv_input, tex_output, project_file, rules_file)
