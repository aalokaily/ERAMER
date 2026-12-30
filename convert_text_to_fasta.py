import sys
import fileinput

if len(sys.argv) != 2:
    sys.stderr.write("Usage: python3 convert_text_to_fasta.py <peptide file>\n")
    sys.exit(1)

peptide_file = sys.argv[1]

for line in fileinput.input(peptide_file):
    tmp = line.strip().split("\t")
    if not tmp[0]:
        continue
    print(">" + tmp[0])
    print(tmp[0])
