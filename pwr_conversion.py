# Copyright (c)  SK Hynix, Inc.  All rights reserved.                                             
#                                                                                                                                                         
# This file is a Confidential & Proprietary product of SK Hynix, Inc.             
# Major changes:
#	v1.0, 11/4/2022 by Sean
#            fix the gap to the real time unit, due to sample interval of power of 2, 65536us
#	v0.1, 10/31/2022 by Sean


import sys
import csv 

OUT_F_1SEC = "pwr_1s.csv"
OUT_F_SUMMARY = "pwr_summary.csv"

#Every adjust interval fixes the diff caused by 65536us interval sample
#   1800sec workload = 1.048*1800 = 1887.4sec 
#      => Will generate 87sec gap at the end, gradually increasing.
#   To make 87sec gap into 0, 
#         we reduce some slots use 16 samples for 1sec, and some use 10 samples for 1sec
#         the ratio of (16, 10) samples will be (0.875, 0.125) or
#                                               (1575sec, 225sec) for 1800sec case
#         Repeating samples of (7x16+1x10) unit.
#           At the end of 1800sec, it will be 1798.9632us with a gap of 1.0368sec.

INTERVAL_1SEC_MAIN = 16 #   16*65536 = 1.048576 sec
INTERVAL_1SEC_ADJUST = 10 # 10*65536 = 0.65536 sec
ADJUST_1SEC = 7 # 7 x MAIN + 1 x ADJUST = 7.995 sec  Every 8sec will generate 0.005sec gap.

CURRENT_SEC_LIMIT = 250 #Current data collection duration = 251 sec

if (len(sys.argv) != 2):
    print("Usage: pwr_conversion.py input_file_name")
else:

#Input file must contain two columns, Time stamp and power value. Interval=65536us. 
    IN_F = sys.argv[1]
    print('Input File=' + IN_F)
#    data = pd.read_csv(IN_F)

    sec_count=0
    metric_count=0
    do_sec_calculation = 0
    adjust_sec_count = 0
    with open(IN_F, 'r') as file:
        csv_data = csv.reader(file, delimiter=',')
        for attributes in csv_data:
            if (not attributes[0].isnumeric() and attributes[0] != 'C' ): #Workload Name
                print(attributes[0]);
                out_f = open(attributes[0]+'.csv', 'w')
                out_f_s = open(attributes[0]+'_summary.csv', 'w')
                interval_start=0
                max_metric = 0 
                min_metric = 999999
                avg_metric = 0
                sec_count = 0
                adjust_period = 0
                out_f.write('Time (sec), Max, Avg, Min\n')
                interval_cnt=0
                max=0
                min=999999
                sum = 0
            else: # number
                attr_num = [eval(i) for i in attributes]

#                print(interval_cnt, attr_num)

                sum = sum + attr_num[1]
                if attr_num[1] > max:
                    max = attr_num[1]
                if attr_num[1] < min:
                    min = attr_num[1];
                if (adjust_period == 0): #Main 1sec
                    if (interval_cnt >= (INTERVAL_1SEC_MAIN - 1)): #data end for 1sec
                            do_sec_calculation = 1
                else: #Adjust 1sec
                    if (interval_cnt >= (INTERVAL_1SEC_ADJUST - 1)): #data end for 1sec
                            do_sec_calculation = 1
                            adjust_period = 0

                interval_cnt = interval_cnt + 1

                if (do_sec_calculation == 1): #data end for 1sec
                    do_sec_calculation = 0
                    sec_count = sec_count + 1
                    avg = float (sum / interval_cnt)
                    out_line = "{:4d}, {:4f}, {:4f}, {:4f} \n".format(sec_count, max, avg, min)
#                   print(out_line)
                    out_f.write(out_line)
                    interval_cnt = 0
                    sum = 0 
                    max=0
                    min=999999
                    if (max_metric < max):
                            max_metric = max
                    if (min_metric > min):
                            min_metric = min
                    avg_metric = avg_metric + avg

                    adjust_sec_count = adjust_sec_count + 1
                    if (adjust_sec_count > ADJUST_1SEC):  
                            adjust_period = 1
                            adjust_sec_count = 0
                            
    avg_metric = float (avg_metric / sec_count)
    out_line = "{:4f}, {:4f}, {:4f} \n".format(max_metric, avg_metric, min_metric)
    out_f_s.write(out_line)
    out_f.close()
    out_f_s.close()
