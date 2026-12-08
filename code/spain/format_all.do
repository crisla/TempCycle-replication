* >>>>>>>>>>>>>>>>>>>>>>>>>>> [RAW-PATHS COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>>>
* Original version: read and wrote the MCVL data under code/spain/rawfiles/.
* To restore: remove the /* and */ around it and delete the ADDED block below.
/*


* FORMAT ALL FILES * * * * * * * * * * * * * * * * * * * * * * * * * * 


* First, formal the personal file, containing all the demographic variables
* -------------------------------------------------------------------------

forvalues yy= $start_year / $end_year {
	local y =  substr("`yy'",3,4)
	
	* First check we have not been here before
	capture confirm file "./rawfiles/afilianon`yy'.dta"
	if _rc != 0 {
      clear 
	
	* FORMAT PERSONAL FILES * * * * * * * * * * * * * * * * * * * * * * * * * * 
	capture confirm file "./rawfiles/`yy'/personal`y'.dta"
	if _rc != 0 {
      clear 
	  
	  if inrange(`yy', 2006, 2008) {
		insheet using "./rawfiles/`yy'/PERSANON.trs", delimiter(";")
		quietly do "./rawfiles/personal_format.do"
		save "./rawfiles/`yy'/personal`y'.dta", replace
	  }
	  else {
	  	insheet using "./rawfiles/`yy'/MCVL`yy'PERSONAL_CDF.txt", delimiter(";")
		quietly do "./rawfiles/personal_format.do"
		save "./rawfiles/`yy'/personal`y'.dta", replace
	  }
  }
	else {
      display "Personal file for `yy' already exists, skipping."
  }

  
  * FORMAT PENSION FILES * * * * * * * * * * * * * * * * * * * * * * * * * * 
  capture confirm file "./rawfiles/`yy'/pension`y'.dta"
	if _rc != 0 {
      clear 
	  
	  if inrange(`yy', 2006, 2008) {
		insheet using "./rawfiles/`yy'/PREANON.trs", delimiter(";")
		quietly do "./rawfiles/pension_format.do"
		save "./rawfiles/`yy'/pension`y'.dta", replace
	  }
	  
	  else {
	  	insheet using "./rawfiles/`yy'/MCVL`yy'PRESTAC_CDF.txt", delimiter(";")
		if `yy' < 2017{
			quietly do "./rawfiles/pension_format.do"
		}
		else {
			quietly do "./rawfiles/pension_format17.do"
		}
		
		save "./rawfiles/`yy'/pension`y'.dta", replace
	  }
  }
	else {
      display "Pension file for `yy' already exists, skipping."
  }

  
  * FORMAT AFILIATION FILES * * * * * * * * * * * * * * * * * * * * * * * * * * 
	* Now with afiliation file
	  
	  if inrange(`yy', 2006, 2008) {
	  	* 3 pieces
		forvalues i=1/3{
			clear 
			insheet using "./rawfiles/`yy'/AFILANON`i'.trs", delimiter(";")
			save "./rawfiles/`yy'/afilianon`y'`i'.dta", replace
			}
		* Append all pieces
		use "./rawfiles/`yy'/afilianon`y'1.dta"
		forvalues i=2/3{		
			append using "./rawfiles/`yy'/afilianon`y'`i'.dta"
			}
	  }
	  
	  else if inrange(`yy', 2009, 2012) {
		*3 pieces, different format
		forvalues i=1/3{
			clear 
			insheet using "./rawfiles/`yy'/MCVL`yy'AFILIAD`i'_CDF.txt", delimiter(";")
			save "./rawfiles/`yy'/afilianon`y'`i'.dta", replace
			}
		* Append all pieces
		use "./rawfiles/`yy'/afilianon`y'1.dta"
		forvalues i=2/3{		
			append using "./rawfiles/`yy'/afilianon`y'`i'.dta"
			}
	  }
		
	  else {
		* 4 pieces, new format
		forvalues i=1/4{
			clear 
			insheet using "./rawfiles/`yy'/MCVL`yy'AFILIAD`i'_CDF.txt", delimiter(";")
			save "./rawfiles/`yy'/afilianon`y'`i'.dta", replace
		}
		* Append all pieces
		use "./rawfiles/`yy'/afilianon`y'1.dta"
		forvalues i=2/4{		
			append using "./rawfiles/`yy'/afilianon`y'`i'.dta"
			}			
		}
	
		
	* Big format
	if `yy'>=2020 {
		quietly do "./rawfiles/format_afilianon_2020.do"		
	}
	else {
		quietly do "./rawfiles/format_afilianon.do"		
	}
	
	* Add personal file
	merge m:1 id using "./rawfiles/`yy'/personal`y'.dta"
	drop if _merge==2
	drop _merge
	
	* Add pension file
	append using "./rawfiles/`yy'/pension`y'.dta"
	
	* Tie up the pension file to the afiliation file
	quietly do "./rawfiles/pension_append.do"
	
	* Changing the end dates of retirement: death
	by id: replace death=death[_n-1] if death==.
	tostring death, replace
	replace dtout = date(death,"YM") if dtout==.
	* Changing the end dates of retirement: ongoing
	replace dtout = td(31dec`yy') if dtout==.
// 	by id: replace year=year[_n-1] if year==.

	save "./rawfiles/afilianon`yy'.dta", replace
	
	* Clean up
	  if inrange(`yy', 2006, 2008) {
			* 3 pieces
			forvalues i=1/3{
				erase "./rawfiles/`yy'/afilianon`y'`i'.dta"
				}
	  }
		else{
			forvalues i=1/4{
				erase "./rawfiles/`yy'/afilianon`y'`i'.dta"
			}
		}
		
	display "Year `yy' Done."
		
	}
  
  else {
      display "Afiliation file for `yy' already exists, skipping."
  }
  
  // end of year loop
  
}
*/
* <<<<<<<<<<<<<<<<<<<<<<<<< [RAW-PATHS COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<<<

* >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [RAW-PATHS ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
* Same code as above. Only change: the MCVL data files (.txt/.trs inputs and the
* .dta files made from them) are read from and written to ${raw_dir}
* (= data/raw/spain/rawfiles, set in master.do) instead of ./rawfiles.
* The helper do-files (quietly do "./rawfiles/...do") still run from
* code/spain/rawfiles/, where they are shipped.


* FORMAT ALL FILES * * * * * * * * * * * * * * * * * * * * * * * * * * 


* First, formal the personal file, containing all the demographic variables
* -------------------------------------------------------------------------

forvalues yy= $start_year / $end_year {
	local y =  substr("`yy'",3,4)
	
	* First check we have not been here before
	capture confirm file "${raw_dir}/afilianon`yy'.dta"
	if _rc != 0 {
      clear 
	
	* FORMAT PERSONAL FILES * * * * * * * * * * * * * * * * * * * * * * * * * * 
	capture confirm file "${raw_dir}/`yy'/personal`y'.dta"
	if _rc != 0 {
      clear 
	  
	  if inrange(`yy', 2006, 2008) {
		insheet using "${raw_dir}/`yy'/PERSANON.trs", delimiter(";")
		quietly do "./rawfiles/personal_format.do"
		save "${raw_dir}/`yy'/personal`y'.dta", replace
	  }
	  else {
	  	insheet using "${raw_dir}/`yy'/MCVL`yy'PERSONAL_CDF.txt", delimiter(";")
		quietly do "./rawfiles/personal_format.do"
		save "${raw_dir}/`yy'/personal`y'.dta", replace
	  }
  }
	else {
      display "Personal file for `yy' already exists, skipping."
  }

  
  * FORMAT PENSION FILES * * * * * * * * * * * * * * * * * * * * * * * * * * 
  capture confirm file "${raw_dir}/`yy'/pension`y'.dta"
	if _rc != 0 {
      clear 
	  
	  if inrange(`yy', 2006, 2008) {
		insheet using "${raw_dir}/`yy'/PREANON.trs", delimiter(";")
		quietly do "./rawfiles/pension_format.do"
		save "${raw_dir}/`yy'/pension`y'.dta", replace
	  }
	  
	  else {
	  	insheet using "${raw_dir}/`yy'/MCVL`yy'PRESTAC_CDF.txt", delimiter(";")
		if `yy' < 2017{
			quietly do "./rawfiles/pension_format.do"
		}
		else {
			quietly do "./rawfiles/pension_format17.do"
		}
		
		save "${raw_dir}/`yy'/pension`y'.dta", replace
	  }
  }
	else {
      display "Pension file for `yy' already exists, skipping."
  }

  
  * FORMAT AFILIATION FILES * * * * * * * * * * * * * * * * * * * * * * * * * * 
	* Now with afiliation file
	  
	  if inrange(`yy', 2006, 2008) {
	  	* 3 pieces
		forvalues i=1/3{
			clear 
			insheet using "${raw_dir}/`yy'/AFILANON`i'.trs", delimiter(";")
			save "${raw_dir}/`yy'/afilianon`y'`i'.dta", replace
			}
		* Append all pieces
		use "${raw_dir}/`yy'/afilianon`y'1.dta"
		forvalues i=2/3{		
			append using "${raw_dir}/`yy'/afilianon`y'`i'.dta"
			}
	  }
	  
	  else if inrange(`yy', 2009, 2012) {
		*3 pieces, different format
		forvalues i=1/3{
			clear 
			insheet using "${raw_dir}/`yy'/MCVL`yy'AFILIAD`i'_CDF.txt", delimiter(";")
			save "${raw_dir}/`yy'/afilianon`y'`i'.dta", replace
			}
		* Append all pieces
		use "${raw_dir}/`yy'/afilianon`y'1.dta"
		forvalues i=2/3{		
			append using "${raw_dir}/`yy'/afilianon`y'`i'.dta"
			}
	  }
		
	  else {
		* 4 pieces, new format
		forvalues i=1/4{
			clear 
			insheet using "${raw_dir}/`yy'/MCVL`yy'AFILIAD`i'_CDF.txt", delimiter(";")
			save "${raw_dir}/`yy'/afilianon`y'`i'.dta", replace
		}
		* Append all pieces
		use "${raw_dir}/`yy'/afilianon`y'1.dta"
		forvalues i=2/4{		
			append using "${raw_dir}/`yy'/afilianon`y'`i'.dta"
			}			
		}
	
		
	* Big format
	if `yy'>=2020 {
		quietly do "./rawfiles/format_afilianon_2020.do"		
	}
	else {
		quietly do "./rawfiles/format_afilianon.do"		
	}
	
	* Add personal file
	merge m:1 id using "${raw_dir}/`yy'/personal`y'.dta"
	drop if _merge==2
	drop _merge
	
	* Add pension file
	append using "${raw_dir}/`yy'/pension`y'.dta"
	
	* Tie up the pension file to the afiliation file
	quietly do "./rawfiles/pension_append.do"
	
	* Changing the end dates of retirement: death
	by id: replace death=death[_n-1] if death==.
	tostring death, replace
	replace dtout = date(death,"YM") if dtout==.
	* Changing the end dates of retirement: ongoing
	replace dtout = td(31dec`yy') if dtout==.
// 	by id: replace year=year[_n-1] if year==.

	save "${raw_dir}/afilianon`yy'.dta", replace
	
	* Clean up
	  if inrange(`yy', 2006, 2008) {
			* 3 pieces
			forvalues i=1/3{
				erase "${raw_dir}/`yy'/afilianon`y'`i'.dta"
				}
	  }
		else{
			forvalues i=1/4{
				erase "${raw_dir}/`yy'/afilianon`y'`i'.dta"
			}
		}
		
	display "Year `yy' Done."
		
	}
  
  else {
      display "Afiliation file for `yy' already exists, skipping."
	  * >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [SKIP-LOAD ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
	  * When the formatted file already exists, formatting is skipped but the
	  * file was never loaded, so main_retro.do stopped with "no variables
	  * defined" (r(111)). Load the existing file so the pipeline continues.
	  * To undo: delete this block.
	  use "${raw_dir}/afilianon`yy'.dta", clear
	  display "Loaded existing ${raw_dir}/afilianon`yy'.dta, continuing."
	  * <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [SKIP-LOAD ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<
  }

  // end of year loop

}
* <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [RAW-PATHS ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<
