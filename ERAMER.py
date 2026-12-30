#!/usr/bin/env python3
"""
ERAMER - ERAP1 trimming score calculator.

Version 1.1.0

Changes relative to 1.0.0:

  1. Removed the vestigial length-weight term. compute_specificty() added
     All_weights[str(l) + "_length_weight"] to the positional mean. No
     such entry exists on any sheet of PWM.xlsx, so the defaultdict
     returned 0.0 for every length and the term never contributed.
     Precursor length is represented by the separate per-length sheets,
     so the term is not needed. The line is deleted rather than filled
     in, and scores are unchanged from 1.0.0.

  2. Score columns are now aligned to fixed per-length columns. Version
     1.0.0 printed len(scores) values immediately after the average, so
     an 11-mer's scores appeared under the "precursor 16/15/14" headers.
     Each trim score is now written under the column for its own
     precursor length, with empty cells elsewhere. Output from 1.0.0 is
     not comparable column-for-column with output from 1.1.0.

  3. Precursors with no trim steps no longer emit a bare blank line.
     A 9-mer with expected epitope length 9 or 10 produced
     range(9, 9, -1) and range(9, 10, -1), both empty, and fell through
     to a lone newline. Such rows now carry an explicit note.

  4. FASTA parsing is record-based. Blank lines no longer raise an
     IndexError, and sequences wrapped over several lines are joined
     into one record instead of being scored separately with a lost
     identifier.

  5. Reads .xlsx via openpyxl under Python 3. xlrd 2.0 removed .xlsx
     support, so the 1.0.0 call to xlrd.open_workbook("PWM.xlsx") fails
     on any current install.

  6. Error rows fill the full row width, so the output parses as a
     rectangular TSV.

Usage:
    python3 ERAMER.py precursors.fasta
    python3 ERAMER.py precursors.fasta --pwm /path/to/PWM.xlsx
"""

import sys
import os
import argparse
from collections import defaultdict

try:
    import openpyxl
except ImportError:
    sys.stderr.write(
        "openpyxl is required to read PWM.xlsx. Install it with:\n"
        "    pip install openpyxl\n"
    )
    sys.exit(1)


AMINO_ACIDS = set("ACDEFGHIKLMNPQRSTVWY")
PRECURSOR_LENGTHS = [9, 10, 11, 12, 13, 14, 15, 16]
DEFAULT_EPITOPE_LENGTHS = [8, 9, 10]

All_weights = defaultdict(float)


def _cell(worksheet, row, col):
    """1-based cell access, returning None for empty cells."""
    return worksheet.cell(row=row, column=col).value


def _as_float(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def read_PWM(xls_file):
    """Load positional weights from the PWM workbook.

    Layout per sheet:
        column B  - residue label (one of the 20 amino acids)
        column C+ - weights for positions 1..length
        row 22    - position label footer, ignored

    Rows are matched on their residue label rather than by fixed row
    number, so inserting or reordering rows does not silently drop
    weights. Each sheet must yield exactly 20 x length values.
    """
    if not os.path.isfile(xls_file):
        sys.stderr.write(
            "Could not find %s. Store PWM.xlsx in the script's directory, "
            "or pass its path with --pwm.\n" % xls_file
        )
        sys.exit(1)

    try:
        workbook = openpyxl.load_workbook(xls_file, data_only=True)
    except Exception as exc:
        sys.stderr.write("Could not open %s: %s\n" % (xls_file, exc))
        sys.exit(1)

    for length_precursor in PRECURSOR_LENGTHS:
        sheet_name = "Length " + str(length_precursor)
        if sheet_name not in workbook.sheetnames:
            sys.stderr.write(
                "Worksheet '%s' is missing from %s.\n" % (sheet_name, xls_file)
            )
            sys.exit(1)

        worksheet = workbook[sheet_name]
        residues_seen = set()

        for row in range(1, worksheet.max_row + 1):
            raw_label = _cell(worksheet, row, 2)
            if raw_label is None:
                continue
            residue = str(raw_label).strip().upper()
            if residue not in AMINO_ACIDS:
                continue
            if residue in residues_seen:
                sys.stderr.write(
                    "Worksheet '%s' has more than one row for residue %s.\n"
                    % (sheet_name, residue)
                )
                sys.exit(1)
            residues_seen.add(residue)

            for col in range(3, 3 + length_precursor):
                weight = _as_float(_cell(worksheet, row, col))
                if weight is None:
                    sys.stderr.write(
                        "Missing weight in '%s' for residue %s at position %d.\n"
                        % (sheet_name, residue, col - 2)
                    )
                    sys.exit(1)
                key = "%d_%s_%d" % (length_precursor, residue, col - 2)
                All_weights[key] = weight

        if residues_seen != AMINO_ACIDS:
            absent = sorted(AMINO_ACIDS - residues_seen)
            sys.stderr.write(
                "Worksheet '%s' is missing rows for residue(s): %s.\n"
                % (sheet_name, ", ".join(absent))
            )
            sys.exit(1)


def compute_specificity(peptide):
    """Mean positional weight for this peptide.

    Precursor length is represented by the per-length PWM sheets, so no
    separate length term is applied here.
    """
    length = len(peptide)
    total = 0.0
    for index, residue in enumerate(peptide):
        total += All_weights["%d_%s_%d" % (length, residue, index + 1)]
    return round(total / length, 6)


def build_header():
    columns = [
        "Precursor ID",
        "Precursor sequence",
        "Expected length of epitope",
        "Average of scores",
    ]
    for length in range(16, 8, -1):
        columns.append("Trimming score of precursor %d" % length)
    columns.append("Note")
    return "\t".join(columns)


def format_row(precursor_id, sequence, epitope_length, scores_by_length, note):
    """Place each trim score under the column for its own precursor length."""
    average = ""
    if scores_by_length:
        values = list(scores_by_length.values())
        average = "%.6f" % (sum(values) / len(values))

    columns = [
        precursor_id,
        sequence,
        "" if epitope_length is None else str(epitope_length),
        average,
    ]
    for length in range(16, 8, -1):
        if length in scores_by_length:
            columns.append("%.6f" % scores_by_length[length])
        else:
            columns.append("")
    columns.append(note)
    return "\t".join(columns)


def read_fasta(path):
    """Yield (identifier, sequence, epitope) records.

    Sequence lines may be wrapped over several lines. An optional
    tab-separated second field on a sequence line gives the epitope.
    """
    handle = sys.stdin if path == "-" else open(path)
    try:
        identifier = None
        sequence_parts = []
        epitope = None

        for raw_line in handle:
            line = raw_line.rstrip("\r\n")
            if not line.strip():
                continue

            if line.startswith(">"):
                if identifier is not None or sequence_parts:
                    yield identifier, "".join(sequence_parts), epitope
                identifier = line[1:].strip()
                sequence_parts = []
                epitope = None
                continue

            fields = line.split("\t")
            sequence_parts.append(fields[0].strip().upper())
            if len(fields) > 1 and fields[1].strip():
                epitope = fields[1].strip().upper()

        if identifier is not None or sequence_parts:
            yield identifier, "".join(sequence_parts), epitope
    finally:
        if handle is not sys.stdin:
            handle.close()


def main():
    parser = argparse.ArgumentParser(
        description="Predict ERAP1 trimming scores for precursor peptides."
    )
    parser.add_argument(
        "precursors",
        help="FASTA file of precursor peptides, or - for stdin.",
    )
    parser.add_argument(
        "--pwm",
        default="PWM.xlsx",
        help="Path to the PWM workbook (default: PWM.xlsx).",
    )
    args = parser.parse_args()

    read_PWM(args.pwm)

    print(build_header())

    for record_number, (identifier, sequence, epitope) in enumerate(
        read_fasta(args.precursors), start=1
    ):
        label = identifier if identifier else "record_%d" % record_number

        if not sequence:
            print(format_row(label, "", None, {}, "no sequence for this record."))
            continue

        prec_length = len(sequence)

        if not 9 <= prec_length <= 16:
            print(format_row(
                label, sequence, None, {},
                "length is not within length range. The length of precursor "
                "that typically processed by ERAP1 enzyme is 9-16aa."
            ))
            continue

        bad = sorted({r for r in sequence if r not in AMINO_ACIDS})
        if bad:
            print(format_row(
                label, sequence, None, {},
                "contains non-amino-acidic content: %s" % ", ".join(bad)
            ))
            continue

        if epitope:
            epitope_lengths = [len(epitope)]
        else:
            epitope_lengths = list(DEFAULT_EPITOPE_LENGTHS)

        for epitope_length in epitope_lengths:
            scores_by_length = {}
            for length in range(prec_length, epitope_length, -1):
                scores_by_length[length] = compute_specificity(sequence[-length:])

            note = "" if scores_by_length else (
                "no trimming steps: precursor length %d is not longer than "
                "the expected epitope length %d." % (prec_length, epitope_length)
            )

            print(format_row(
                label, sequence, epitope_length, scores_by_length, note
            ))


if __name__ == "__main__":
    main()
