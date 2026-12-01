# MetabolicSupportDatabaseScraper
A small solution created for Metabolic Support UK. Takes files from the WHO Mortailty Database, scrapes them for info, then compares mortality rates between different diseases and age, sex, and location ranges.

This app was designed for use with the WHO Mortality database (https://dmdbapp.ddnsfree.com/) - Specifically the "A" sheets (Comparisons between various causes of death in one selected country)

How to use:
- Download an excel file from the WMD and drop it into the "sheets" folder. It will be renamed automatically when "WHO Database Parser.exe" opens
- Select the year, age range, and sex, as well as the ICD code you want to compare
- Select "Load Matching Files", then select the countries you want to compare from the list.
- Select "Run Comparison & Export"

If a file doesn't appear, it is most likely not in the "sheets" folder or it is the wrong file type (.xlsx only)

Any errors that occur will be logged in the "app.log" file
