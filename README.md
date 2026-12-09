# AERO70042 - Quantification of Aerospace Environmental Impact 

#### Codebase Specification: 


The code you develop must include a script called “main.py” which can be run the 
command “python3 main.py path/to/data” (where /path/to/data is a directory 
containing the Emissions and GC_Output directories from the QAEI coursework input 
data). The script must produce the following – first using only basic methods 
(outputting to a directory called “Results_Basic”), and then using your advanced 
method (outputting to “Results_Advanced”): 

*Numerical results, output to a file called “numerical.dat” and with each output labelled 
appropriately* 

• Total fuel burn and emissions of NOx and nvPM for one year of operations by the 
chosen airline on the chosen route (kg CO2, kg NOx, number of nvPM particles). 
Only cruise emissions are required. 

• Total change in global ozone (Tg) 

• Total number of ozone and PM2.5 mortalities worldwide 

• Climate impact due to NOx and CO2 (tCO2 eq) 

• Climate impact due to contrails (tCO2 eq) 

• Fraction of annual flights producing (%): 

o Net cooling contrail 

o Net warming contrail 

• Total monetary (USD, GBP, or EUR) value of the environmental impacts, broken 
down by climate (CO2, NOx, contrail) and air quality (ozone, PM2.5) 


*Graphical results, as maps – use the cartopy package* 

• Fuelburn.png: Total fuel burned in each 1°×1° degree cell (global map, kg km-2) 

• Ozone.png: Change in surface ozone mixing ratios (global map, pptv) 

• PM.png: Change in surface PM2.5 concentrations (global map, ng m-3)

#### Declaration of Generative AI Use:

Generative AI was used in the development of this codebase. OpenAI Codex was used to support code debugging, organisation, output formatting, and file management, as well as assisting in studying external libraries, published methodologies, and functions not covered in the lectures for the purpose of implementation within this codebase. The author confirms that all intellectual content, modelling decisions, and technical work remain their own.
