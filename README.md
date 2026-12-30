# ERAMER tool
This tool predicts a score for trimming a given peptide by ERAP1 enzyme. The score can be in range from -1 to 1, where 1 indicates high possibility for trimming by ERAP1 enzyme and -1 indicates the opposite.

----------------------------------Software version ----------------------------------

Version 1.1.0.

See the "Changes in version 1.1.0" section below. Output from version 1.0.0 cannot be compared column-for-column with output from this version.

----------------------------------Prerequisite----------------------------------

- Python v3.6 or later.
- openpyxl package at https://pypi.org/project/openpyxl/.

Install the package with:
```
pip install openpyxl
```

Version 1.0.0 used the xlrd package. xlrd 2.0 removed support for .xlsx files, so it can no longer read PWM.xlsx.

----------------------------------Installation----------------------------------

The tool is built using python; there is no need for installation.

PWM.xlsx must be stored in the same directory of the python script (the tables in the PWM.xlsx file were not embedded inside the python script so that the PWMs can be modified more easily in future). A PWM stored elsewhere can be passed with --pwm.


----------------------------------Running ERAMER Tool---------------------------

Run the command:
```
python3 ERAMER.py [fasta file]
```
Where fasta file contain the peptides/precursor sequences in fasta format.

To read a PWM from another location:
```
python3 ERAMER.py [fasta file] --pwm /path/to/PWM.xlsx
```

Sequences may be wrapped over several lines. Blank lines are ignored.

----------------------------------Output formats--------------------------------

The output is a tab-separated table with the following columns:
```
Precursor ID
Precursor sequence
Expected length of epitope
Average of scores
Trimming score of precursor 16
Trimming score of precursor 15
Trimming score of precursor 14
Trimming score of precursor 13
Trimming score of precursor 12
Trimming score of precursor 11
Trimming score of precursor 10
Trimming score of precursor 9
Note
```

Each trimming score appears in the column for its own precursor length. A precursor shorter than 16 aa leaves the columns above its length empty. For example, an 11 aa precursor writes scores under "Trimming score of precursor 11", "10" and "9", and leaves "16" through "12" empty.

The Note column carries the reason when no scores could be computed for a record.

Every row has the same number of columns, so the output can be read directly as a TSV.

----------------------------------Samples test---------------------------------

Running the following command given that "test.fasta" is sample fasta file that is provided in the github package:

```
python3 ERAMER.py test.fasta
```

will output the following:
```
Precursor ID	Precursor sequence	Expected length of epitope	Average of scores	Trimming score of precursor 16	Trimming score of precursor 15	Trimming score of precursor 14	Trimming score of precursor 13	Trimming score of precursor 12	Trimming score of precursor 11	Trimming score of precursor 10	Trimming score of precursor 9	Note
peptide1	GGGGGVVVVVVAAAEE	8	0.085323	0.082079	0.102341	0.098547	0.052170	0.060521	0.069076	0.085425	0.132424	
peptide1	GGGGGVVVVVVAAAEE	9	0.078594	0.082079	0.102341	0.098547	0.052170	0.060521	0.069076	0.085425		
peptide1	GGGGGVVVVVVAAAEE	10	0.077456	0.082079	0.102341	0.098547	0.052170	0.060521	0.069076			
peptide2	GGGGGVVVVVVVVVVVVVVVVVVVV											length is not within length range. The length of precursor that typically processed by ERAP1 enzyme is 9-16aa.
peptide3	GGGGGVVVVVV	8	0.038646						0.025999	0.050784	0.039154	
peptide3	GGGGGVVVVVV	9	0.038392						0.025999	0.050784		
peptide3	GGGGGVVVVVV	10	0.025999						0.025999			
peptide4	GGGGGVVV''VVV											contains non-amino-acidic content: '
peptide5	LLLLLLLLLLLAAAAA	8	0.273310	0.302437	0.297252	0.291327	0.282246	0.259116	0.251543	0.238311	0.264251	
peptide5	LLLLLLLLLLLAAAAA	9	0.274605	0.302437	0.297252	0.291327	0.282246	0.259116	0.251543	0.238311		
peptide5	LLLLLLLLLLLAAAAA	10	0.280654	0.302437	0.297252	0.291327	0.282246	0.259116	0.251543			
```

Note that for each precursor, the tool will compute the specificity for each expected epitope length 8, 9, and 10. For validation process (which was performed in the paper) or in case epitope/s are known, add (in the fasta file) each epitope associated with a precursor and place it next to the precursor separated by tab (\t). Then, for each precursor the specificity will be computed where the expected epitope-length is the length of the given epitope (not 8, 9, and 10).

For a precursor of length L and an expected epitope of length Y, one score is computed for each trimming step, that is for each intermediate of length L, L-1, ... Y+1. The score of an intermediate is the average of the PWM specificities of its amino acids, read from the sheet for that intermediate length. The "Average of scores" column is the mean of those per-step scores.

----------------------------------Changes in version 1.1.0----------------------------------

- Trimming scores are now written in the column matching their own precursor length. Version 1.0.0 wrote them immediately after the "Average of scores" column, so for a precursor shorter than 16 aa the scores appeared under the wrong headers. For example, peptide3 in the sample above is an 11 aa precursor; version 1.0.0 printed its three scores under the headers for precursors 16, 15 and 14, whereas version 1.1.0 prints them under 11, 10 and 9. Any output kept from version 1.0.0 should be re-read with this in mind.
- Removed an unused length-weight term from the score calculation. It read an entry that is not present in PWM.xlsx and always contributed zero, so scores are identical to version 1.0.0. Precursor length is represented by the per-length PWM sheets.
- A precursor no longer than its expected epitope length now produces a row with an explanatory note instead of a blank line.
- Records with an unsupported length or non-amino-acid content now fill the full row width instead of ending after three columns.
- Blank lines in the fasta file no longer stop the run with an error, and sequences wrapped over several lines are read as one record.
- Switched from xlrd to openpyxl, and from Python 2 to Python 3.
- Ported convert_text_to_fasta.py to Python 3. Its behaviour is unchanged: it reads a plain list of peptides and writes each one as a fasta record whose identifier is the peptide itself. Blank lines are now skipped, and running it without an argument prints a usage message instead of raising an IndexError.

----------------------------------Contacts----------------------------------

For more queries or questions, please contact
Anas Al-okaily, anas.alokaily.uconn@gmail.com


Last update: 12/2026
