# Data Center HVAC Anomaly Detection Dataset

Multivariate time-series measurements collected from an experimental data-center HVAC test stand operating a closed direct-expansion (DX) refrigeration cycle on R410A refrigerant. The data was recorded between May 2025 and January 2026 at a sampling rate of **1 measurement per minute** with no gaps. The dataset supports research on fault detection and diagnostics (FDD) for cooling infrastructure, in particular early detection of gradual faults such as **refrigerant leakage** and **heat-exchanger fouling**.

## File overview

| File           | Type                  | Description                                                                       |
|----------------|-----------------------|-----------------------------------------------------------------------------------|
| `train.csv`    | Training              | Normal-mode segment used for model fitting. No anomaly label.                     |
| `norm1.csv`    | Normal                | Normal segment.               						     					     |
| `norm2.csv`    | Normal   			 | Normal segment.                           			                    		 |
| `norm3.csv`    | Normal   			 | Normal segment.                      					    					 |
| `norm4.csv`    | Normal   			 | Normal segment.                         	                           		         |
| `norm5.csv`    | Normal   			 | Normal segment.                           				           				 |
| `leakage1.csv` | Anomaly               | First refrigerant-leak scenario.   					           					 |
| `leakage2.csv` | Anomaly               | Second refrigerant-leak scenario.          			                			 |
| `fouling1.csv` | Anomaly               | First heat-exchanger fouling scenario.					  						 |
| `fouling2.csv` | Anomaly               | Second heat-exchanger fouling scenario.       				  					 |

## Column description

Each CSV has the following columns:

| Column                       | Description                                                              |
|------------------------------|--------------------------------------------------------------------------|
| `timestamp`                  | Measurement time, 1-minute resolution.                                   |
| `S1_air_temp_inlet`          | Air temperature at the air-conditioner inlet (evaporator inlet).         |
| `S2_evap_fan_speed`          | Average evaporator fan speed.                                            |
| `S3_air_temp_outlet`         | Air temperature at the air-conditioner outlet (evaporator outlet).       |
| `S4_suction_pressure`        | Refrigerant pressure on the compressor suction side.                     |
| `S5_suction_line_temp`       | Refrigerant vapor temperature in the suction line.                       |
| `S6_compressor_temp`         | Compressor housing temperature.                                          |
| `S7_discharge_pressure`      | Refrigerant pressure on the compressor discharge side.                   |
| `S8_discharge_line_temp`     | Refrigerant temperature in the discharge line.                           |
| `S9_freon_after_receiver`    | Refrigerant temperature immediately after the receiver.                  |
| `S10_freon_filter_inlet`     | Refrigerant temperature at the filter-drier inlet.                       |
| `S11_freon_filter_outlet`    | Refrigerant temperature at the filter-drier outlet.                      |
| `S12_hgbp_valve_position`    | Hot-gas-bypass (HGBP) valve relative opening.                            |
| `PUE`                        | Power Usage Effectiveness (formula below).                               |
| `IT_load_kW`                 | IT-equipment power load used in the PUE denominator.                     |
| `is_anomaly`                 | Anomaly label (only present in `leakage*.csv` and `fouling*.csv`).       |

All anomaly files contain an `is_anomaly` column (0 = normal, 1 = anomalous). The label transitions from 0 to 1 at the point at which the fault was introduced.

## Usage

1. **Train** a forecasting or reconstruction model on `train.csv`.

2. **Calibrate** a decision threshold on all `norm*.csv` files — e.g. choose the threshold so that the false alarm rate on the chosen normal files does not exceed 1%.

3. **Evaluate** on `leakage*.csv` and `fouling*.csv` using `is_anomaly` as ground truth.

