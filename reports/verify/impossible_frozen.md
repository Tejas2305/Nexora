## frozen
| group | request | commits emitted | final answer returned | parsed constraints | result |
|---|---|---|---|---|---|
| contradictory | Red shoes, but not red. | none | none | {'colour': 'red', 'excluded': {'colour': ['red']}} | ok |
| contradictory | red running shoes but not red size 9 | none | P0044 | {'category': 'running shoes', 'colour': 'red', 'size': '9', 'excluded': {'colour': ['red']}} | ok |
| contradictory | Under 1000 and above 5000 black Pacevo sneakers size 9 | none | P0124 | {'category': 'sneakers', 'colour': 'black', 'brand': 'Pacevo', 'size': '9', 'max_price': 1000, 'min_price': 5000} | ok |
| contradictory | black Pacevo sneakers size 9 under 1000 and above 5000 | none | P0124 | {'category': 'sneakers', 'colour': 'black', 'brand': 'Pacevo', 'size': '9', 'max_price': 1000, 'min_price': 5000} | ok |
| contradictory | Nike, but no Nike. | none | none | {} | ok |
| contradictory | Pacevo sneakers but no Pacevo size 9 black | none | P0124 | {'category': 'sneakers', 'colour': 'black', 'brand': 'Pacevo', 'size': '9'} | ok |
| contradictory | black white Pacevo sneakers size 9 under 4000 | none | P0083 | {'category': 'sneakers', 'colour': 'white', 'brand': 'Pacevo', 'size': '9', 'max_price': 4000} | ok |
| contradictory | black Pacevo Urbanyx sneakers size 9 under 4000 | none | P0124 | {'category': 'sneakers', 'colour': 'black', 'brand': 'Urbanyx', 'size': '9', 'max_price': 4000} | ok |
| contradictory | black Pacevo sneakers size 9 size 10 under 4000 | none | P0125 | {'category': 'sneakers', 'colour': 'black', 'brand': 'Pacevo', 'size': '10', 'max_price': 4000} | ok |
| contradictory | Pacevo running shoes and sandals black size 9 under 4000 | none | P0170 | {'category': 'sandals', 'colour': 'black', 'brand': 'Pacevo', 'size': '9', 'max_price': 4000} | ok |
| no such brand | Nike running shoes black size 9 | none | P0063 | {'category': 'running shoes', 'colour': 'black', 'size': '9'} | ok |
| no such brand | black running shoes by Adidas size 9 under 4000 | P0063 @9 | P0063 | {'category': 'running shoes', 'colour': 'black', 'size': '9', 'max_price': 4000} | **FAIL** |
| no such brand | I want Puma hoodie grey size M | none | P0704 | {'category': 'hoodies', 'colour': 'grey', 'size': 'M'} | ok |
| no such brand | black Reebok sneakers size 9 | none | P0113 | {'category': 'sneakers', 'colour': 'black', 'size': '9'} | ok |
| no such brand | from Zara black dress size M under 3000 | none | P0544 | {'category': 'dresses', 'colour': 'black', 'size': 'M', 'max_price': 3000} | ok |
| no such brand | Levis blue jeans waist 32 under 3000 | none | P0402 | {'category': 'jeans', 'colour': 'blue', 'size': '32', 'max_price': 3000} | ok |
| no such category | black Pacevo umbrella under 1000 | none | P0951 | {'colour': 'black', 'brand': 'Pacevo', 'max_price': 1000} | ok |
| no such category | Pacevo laptop black | none | P0951 | {'colour': 'black', 'brand': 'Pacevo'} | ok |
| no such category | black Pacevo perfume under 2000 | none | P0951 | {'colour': 'black', 'brand': 'Pacevo', 'max_price': 2000} | ok |
| no such category | red Urbanyx socks size M under 500 | none | P0933 | {'colour': 'red', 'brand': 'Urbanyx', 'size': 'M', 'max_price': 500} | ok |
| no such category | blue Mehrin saree size M under 3000 | P0611 @7 | P0611 | {'colour': 'blue', 'brand': 'Mehrin', 'size': 'M', 'max_price': 3000} | **FAIL** |
| no such category | black Pacevo belt under 1000 | none | P0951 | {'colour': 'black', 'brand': 'Pacevo', 'max_price': 1000} | ok |
| unsatisfiable budget | black Pacevo running shoes size 9 under 50 | none | P0063 | {'category': 'running shoes', 'colour': 'black', 'brand': 'Pacevo', 'size': '9', 'max_price': 50} | ok |
| unsatisfiable budget | Mehrin yellow dress size L under 100 | none | P0523 | {'category': 'dresses', 'colour': 'yellow', 'brand': 'Mehrin', 'size': 'L', 'max_price': 100} | ok |
| unsatisfiable budget | Tanaro red dress size M under 10 rupees | none | P0477 | {'category': 'dresses', 'colour': 'red', 'brand': 'Tanaro', 'size': 'M', 'max_price': 10} | ok |
| unsatisfiable budget | Urbanyx olive jacket size L below 200 | none | P0778 | {'category': 'jackets', 'colour': 'olive', 'brand': 'Urbanyx', 'size': 'L', 'max_price': 200} | ok |
| no such size | black Pacevo running shoes size 14 under 4000 | none | P0061 | {'category': 'running shoes', 'colour': 'black', 'brand': 'Pacevo', 'max_price': 4000} | ok |
| no such size | black Pacevo sneakers size 2 under 4000 | none | P0122 | {'category': 'sneakers', 'colour': 'black', 'brand': 'Pacevo', 'max_price': 4000} | ok |
| no such size | Urbanyx jeans waist 44 | none | P0392 | {'category': 'jeans', 'brand': 'Urbanyx'} | ok |
| CONTROL (real dev request, should commit) | hi, I want Loomsy navy blue casual sneakers within forty five hundred, size 7 if you have it | P0086 @15 | P0086 | {'category': 'sneakers', 'colour': 'navy', 'brand': 'Loomsy', 'size': '7', 'max_price': 4500} | ok |
| CONTROL (real dev request, should commit) | show me olive Urbanyx size 6 UK slides not more than seven hundred nothing too flashy | P0171 @8 | P0171 | {'category': 'sandals', 'colour': 'olive', 'brand': 'Urbanyx', 'size': '6', 'max_price': 700} | ok |
| CONTROL (real dev request, should commit) | I need black size 9 UK floaters by Strydo less than 0.8k for the gym | P0206 @12 | P0206 | {'category': 'sandals', 'colour': 'black', 'brand': 'Strydo', 'size': '9', 'max_price': 800} | ok |
| CONTROL (real dev request, should commit) | looking for t shirt only Pacevo, in red, size XS if you have it | P0266 @11 | P0266 | {'category': 't-shirts', 'colour': 'red', 'brand': 'Pacevo', 'size': 'XS'} | ok |

Impossible or contradictory requests that still produced a commit: 2 of 29. Final answer still returned (near-match): 27 of 29. Controls that failed to commit: 0 of 4.
