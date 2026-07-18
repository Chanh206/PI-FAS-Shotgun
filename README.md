# Laptop-scale shotgun metagenomics pipeline

Candidate: **Duy-Thanh Nguyen**

This repository contains a reproducible, CPU-only workflow for paired-end
shotgun metagenomic data. It performs:

1. read-quality assessment and conservative filtering;
2. bacterial/archaeal taxonomic profiling;
3. independent validation of a possible human-DNA signal;
4. assembly-based antimicrobial resistance (AMR) screening;
5. read-back validation of detected AMR loci; and
6. generation of a final interactive HTML report.

The workflow processes the complete `JC1A` and `JP4D` datasets by default. No
read subsampling was used for the reported results.

## What data are being analysed?

The reads come from a Cuatro Ciénegas, Mexico, pond mesocosm experiment:

- `JC1A`: control mesocosm sediment sample;
- `JP4D`: fertilized pond water sample.

The public training dataset is available from
[Zenodo record 7871630](https://doi.org/10.5281/zenodo.7871630). It contains
paired-end reads that had already undergone adapter trimming before release.

## Hardware and software requirements

- 64-bit Linux;
- no GPU required;
- 12–16 GB RAM recommended;
- at least 20 GB free disk space for the environment, raw data, databases and
  results;
- `conda` or `mamba`;
- an Internet connection for the initial data/database downloads.

An 8 GB computer may be able to run the main microbial and AMR steps, but the
GRCh38 mapping step reached approximately 7.86 GiB RSS in the recorded run.

All analysis programs and pinned versions are declared in `environment.yml`.
You do not need to install FastQC, fastp, sourmash, MEGAHIT or AMRFinderPlus
manually.

## Repository layout

```text
.
├── environment.yml             Conda environment and tool versions
├── raw_data/                   Input FASTQ files and sample metadata
├── Scripts/
│   ├── samples.tsv             Samples and FASTQ filenames
│   ├── config.sh               Central paths and analysis parameters
│   ├── 00*_setup_*.sh          Database setup
│   ├── 01_*.sh                 Quality control
│   ├── 02b_*.sh                Primary taxonomic profiling
│   ├── 02c_*.sh                Human-signal validation
│   ├── 03_*.sh                 Assembly and AMR detection
│   ├── 03b_*.sh                AMR read-back validation
│   ├── 04_generate_report.sh   Final report generation
│   └── run_pipeline.sh         Run all analysis stages in order
├── Results/                    Tables, plots, logs and resource records
└── Report/PI_FAS.html          Final report
```

Raw reads and databases are intentionally excluded from Git because they are
large. The instructions below recreate them.

## Quick start

Run all commands from the repository root, which is the directory containing
this README.

### 1. Clone the repository

```bashc
git clone https://github.com/Chanh206/PI-FAS-Shotgun
cd PI_Feild_Application_Science
```

If the repository has already been downloaded as a ZIP file, extract it, open
a terminal inside the extracted directory, and continue with step 2.

### 2. Create the software environment

Using `mamba` is faster:

```bash
mamba env create -f environment.yml
conda activate pi-fas-metagenomics
```

Alternatively:

```bash
conda env create -f environment.yml
conda activate pi-fas-metagenomics
```

Confirm that the main tools are available:

```bash
fastp --version
sourmash --version
megahit --version
amrfinder --version
```

### 3. Download the input reads

Create the input directory:

```bash
mkdir -p raw_data
```

Download both samples from Zenodo:

```bash
curl -L --fail -o raw_data/JC1A_R1.fastqsanger.gz \
  "https://zenodo.org/records/7871630/files/JC1A_R1.fastqsanger.gz?download=1"
curl -L --fail -o raw_data/JC1A_R2.fastqsanger.gz \
  "https://zenodo.org/records/7871630/files/JC1A_R2.fastqsanger.gz?download=1"
curl -L --fail -o raw_data/JP4D_R1.fastqsanger.gz \
  "https://zenodo.org/records/7871630/files/JP4D_R1.fastqsanger.gz?download=1"
curl -L --fail -o raw_data/JP4D_R2.fastqsanger.gz \
  "https://zenodo.org/records/7871630/files/JP4D_R2.fastqsanger.gz?download=1"
curl -L --fail -o raw_data/metadata.tabular \
  "https://zenodo.org/records/7871630/files/metadata.tabular?download=1"
```

Check that all FASTQ files exist and are valid gzip files:

```bash
ls -lh raw_data/*.gz
gzip -t raw_data/*.gz
```

No output from `gzip -t` means the files passed the integrity check.

### 4. Select a local database directory

The default database directory is `Databases/` inside the repository. Define it
explicitly so every following command uses the same location:

```bash
export DATABASE_DIR="$PWD/Databases"
export THREADS=4
```

These variables apply to the current terminal session. Export them again after
opening a new terminal.

### 5. Download the GTDB and AMRFinderPlus databases

```bash
bash Scripts/00b_setup_sourmash_database.sh
bash Scripts/00_setup_databases.sh
```

The first command downloads and verifies:

- GTDB RS226 sourmash representative sketches: approximately 3.7 GB;
- GTDB RS226 taxonomy: approximately 98 MB.

The second command installs the current AMRFinderPlus database. Database
downloads are not included in the measured analysis runtime.

The recorded analysis reused a **pre-existing local copy of GTDB RS226** on the
analysis laptop. A clean computer does not need the same folder: the setup
script downloads the identical checksum-verified RS226 files into
`$DATABASE_DIR`. The release and filenames—not the original machine's absolute
path—define the database used by this workflow.

Both setup scripts reuse valid existing files. The sourmash download supports
resuming if the connection is interrupted.

### 6. Prepare the human reference index

This index is used only to validate the possible `Homo sapiens` signal. Set its
location without editing the scripts:

```bash
mkdir -p "$DATABASE_DIR/human"
export HUMAN_MMI="$DATABASE_DIR/human/GRCh38.mmi"
```

If you already have a minimap2 index built from GRCh38, point `HUMAN_MMI` to
that `.mmi` file and skip the next commands.

Otherwise, download GRCh38 and build the index:

```bash
curl -L --fail -o "$DATABASE_DIR/human/GRCh38.fa.gz" \
  "https://hgdownload.soe.ucsc.edu/goldenPath/hg38/bigZips/hg38.fa.gz"
minimap2 -d "$HUMAN_MMI" "$DATABASE_DIR/human/GRCh38.fa.gz"
```

Confirm that the index is present:

```bash
ls -lh "$HUMAN_MMI"
```

### 7. Run the complete workflow

Make sure the conda environment and variables are active:

```bash
conda activate pi-fas-metagenomics
export DATABASE_DIR="$PWD/Databases"
export HUMAN_MMI="$DATABASE_DIR/human/GRCh38.mmi"
export THREADS=4
```

Then run:

```bash
bash Scripts/run_pipeline.sh
```

The stages run in this order:

```text
raw FASTQ
  → FastQC and fastp filtering
  → sourmash/GTDB taxonomy
  → GRCh38 validation
  → MEGAHIT assembly
  → AMRFinderPlus
  → read-back coverage validation
  → PI_FAS.html
```

Progress is printed to the terminal and copied into a `step*.log` file inside
each result directory. A completed run ends with a message similar to:

```text
Report written: .../Report/PI_FAS.html
Pipeline wall time: ... seconds
```

### 8. View the report

Open `Report/PI_FAS.html` in a web browser. Because it embeds other project HTML
files with relative links, view it from the cloned repository rather than from
the GitHub source-code preview.

One simple option is to start a local server:

```bash
python -m http.server 8000
```

Then open:

```text
http://localhost:8000/Report/PI_FAS.html
```

Stop the server with `Ctrl+C`.

## Running one stage at a time

Running stages separately is useful for learning or troubleshooting:

```bash
bash Scripts/01_quality_control.sh
bash Scripts/02b_sourmash_taxonomic_profiling.sh
bash Scripts/02c_validate_human_signal.sh
bash Scripts/03_amr_gene_detection.sh
bash Scripts/03b_validate_amr_read_support.sh
bash Scripts/04_generate_report.sh
```

Run them in the listed order because later stages use files created by earlier
stages. The report generator does not invent missing values; unavailable
sections are marked as pending.

## Configuring samples

Sample definitions are stored in `Scripts/samples.tsv`:

| Column | Meaning |
|---|---|
| `sample_id` | Short sample name used in output filenames |
| `r1_file` | R1 FASTQ filename inside `raw_data/` |
| `r2_file` | R2 FASTQ filename inside `raw_data/` |
| `run` | `1` processes the sample; `0` skips it |
| `subsample_pairs` | `0` uses all pairs; a positive integer uses only the first N pairs |
| `description` | Human-readable sample description |

To analyse only JC1A, change the `run` value for JP4D to `0`. Keep the file
tab-delimited; spreadsheet programs may silently convert tabs to commas.

To add a new paired-end sample:

1. copy its compressed R1/R2 FASTQ files into `raw_data/`;
2. add one tab-delimited row to `Scripts/samples.tsv`;
3. set `run` to `1`; and
4. run the pipeline.

FASTQ files must be gzip-compressed and each R1 file must contain the same
number and order of read identifiers as its R2 partner.

## Important configuration variables

Variables can be exported before running a script; editing `Scripts/config.sh`
is normally unnecessary.

| Variable | Default or example | Purpose |
|---|---|---|
| `THREADS` | `4` | CPU threads used by compatible tools |
| `DATABASE_DIR` | `$PWD/Databases` | Parent directory for downloaded databases |
| `HUMAN_MMI` | `$DATABASE_DIR/human/GRCh38.mmi` | GRCh38 minimap2 index |
| `SOURMASH_DB` | Derived from `DATABASE_DIR` | Override the sourmash sketch database |
| `SOURMASH_TAXONOMY` | Derived from `DATABASE_DIR` | Override the GTDB lineage table |
| `AMRFINDER_DB` | Derived from `DATABASE_DIR` | Override the AMRFinderPlus database |
| `QUAL_PHRED` | `20` | fastp quality threshold |
| `WINDOW_SIZE` | `4` | 3′ sliding-window size |
| `MIN_LENGTH` | `50` | Minimum retained read length |

Example using an existing database directory elsewhere on the computer:

```bash
export DATABASE_DIR="$(realpath ../shared_databases)"
export HUMAN_MMI="$DATABASE_DIR/human/GRCh38.mmi"
bash Scripts/run_pipeline.sh
```

The repository therefore remains portable; no user-specific absolute path is
required.

## Output guide

```text
Results/
├── 01_Quality_control/
│   ├── clean_reads/             Filtered paired FASTQ files
│   ├── plots/                   FastQC, fastp and retention reports
│   ├── tables/                  Before/after QC metrics
│   ├── resources/               Per-command runtime and peak RAM
│   └── step1.log
├── 02b_Sourmash_taxonomic_profiling/
│   ├── plots/                   Static and interactive taxonomy charts
│   ├── tables/                  Gather results and rank summaries
│   ├── resources/
│   └── step2b.log
├── 02c_Human_signal_validation/
│   ├── tables/                  GRCh38 mapping summary
│   ├── resources/
│   └── step2c.log
├── 03_AMR_gene_detection/
│   ├── assemblies/              MEGAHIT contigs
│   ├── tables/                  AMRFinderPlus and assembly summaries
│   ├── resources/
│   └── step3.log
└── 03b_AMR_read_support/
    ├── tables/                  AMR depth and breadth summaries
    ├── resources/
    └── step3b.log
```

Each `resources/*.time.txt` file is generated by `/usr/bin/time -v` and records
wall-clock time, CPU utilization and peak resident memory. These files provide
evidence that the workflow was executed rather than only written.

## Methods in plain language

### Quality control

FastQC describes raw and filtered read quality. fastp detects residual paired
adapters, corrects overlapping read pairs, trims a low-quality 3′ tail using a
four-base Q20 window, and removes reads shorter than 50 bases or containing too
many low-quality/ambiguous bases. The settings are conservative because the
public source reads were already adapter-trimmed.

### Taxonomic profiling

sourmash `fastgather` compares read k-mers with GTDB RS226 bacterial and
archaeal species representatives (`k=31`, `scaled=1000`, minimum 10 kbp
overlap). Results are aggregated at phylum, class and order because the closest
species-reference ANI values were too low for defensible species calls.

The interactive chart reports both:

- percentage of the complete query, retaining unclassified sequence in the
  denominator; and
- percentage within only the GTDB-assigned component.

GTDB does not represent human, other eukaryotic or viral sequences. Human DNA
is therefore checked independently by paired-read mapping to GRCh38.

### AMR detection

MEGAHIT assembles filtered reads into contigs of at least 500 bp.
AMRFinderPlus screens those contigs against its curated database. For each
reportable AMR locus, reads are mapped back to the assembly to measure depth
and breadth of support.

An AMR DNA hit does not prove expression, phenotypic resistance, the host
organism or gene mobility. Low-abundance genes may also fail to assemble.

## Optional Kraken2/Bracken diagnostic

Kraken2/Bracken Standard-8 was tested but classified only 2.85% of JC1A and
0.16% of JP4D. It is excluded from the primary pipeline and biological
interpretation, but the diagnostic can be reproduced with:

```bash
export DATABASE_DIR="$PWD/Databases"
export SETUP_KRAKEN=1
bash Scripts/00_setup_databases.sh
bash Scripts/02_taxonomic_profiling.sh
```

This adds a multi-gigabyte download and is not required for the final report.

## Observed runtime and resource use

For the recorded full-data run:

- no GPU was used;
- summed primary sequential wall time was approximately 15 minutes;
- largest observed peak RSS was approximately 7.86 GiB during GRCh38 mapping;
- sourmash gather used approximately 4 GiB RAM;
- both samples used all read pairs; and
- database download/extraction time was excluded.

Runtime depends on CPU, storage speed, network speed and thread count. The
observed run was comfortably below the assignment limit of 8 hours on a
12–16 GB laptop.

## Troubleshooting

### `Required command not found`

Activate the environment before running the scripts:

```bash
conda activate pi-fas-metagenomics
```

### `Clean reads missing`

Run quality control first:

```bash
bash Scripts/01_quality_control.sh
```

### `sourmash DB missing`

Check `DATABASE_DIR`, then rerun:

```bash
export DATABASE_DIR="$PWD/Databases"
bash Scripts/00b_setup_sourmash_database.sh
```

### `Human minimap2 index missing`

Set `HUMAN_MMI` in the current terminal and confirm the file exists:

```bash
export HUMAN_MMI="$PWD/Databases/human/GRCh38.mmi"
ls -lh "$HUMAN_MMI"
```

### Database checksum failure

Do not disable checksum validation. Confirm that there is enough free disk
space and rerun the setup script; it will resume an incomplete sourmash
download. A full-sized file with an invalid checksum is preserved with an
`.invalid.<timestamp>` suffix for inspection.

### Report opens but embedded FastQC/taxonomy panels are blank

Keep the `Report/` and `Results/` directories together and open the report from
the repository. If the browser blocks local embedded files, use:

```bash
python -m http.server 8000
```

and visit `http://localhost:8000/Report/PI_FAS.html`.

### The computer has only 8 GB RAM

Run with fewer threads and, if necessary, omit the optional human-validation
stage:

```bash
export THREADS=2
bash Scripts/01_quality_control.sh
bash Scripts/02b_sourmash_taxonomic_profiling.sh
bash Scripts/03_amr_gene_detection.sh
bash Scripts/03b_validate_amr_read_support.sh
bash Scripts/04_generate_report.sh
```

The final report will mark unavailable human-validation results as pending.

## Reproducibility and AI disclosure

- Software versions are pinned in `environment.yml`.
- Database release, paths and parameters are recorded in result tables.
- Commands and timestamps are recorded in per-stage logs.
- Runtime and memory use are recorded by `/usr/bin/time -v`.
- Raw FASTQ files are treated as read-only inputs.
- The reported run did not subsample either sample.

ChatGPT assisted with pipeline coding, report structure and
reproducibility review. Biological outputs were produced by the documented
command-line tools.