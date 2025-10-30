# Copyright (c)  Solidigm Technology Inc.  All rights reserved.
#
#
# File			:	quarch_measurement.py
# version		:	v0.1
# date			:	11/02/2022
# author		:	Rajnish Mishra @Competitive Analysis (rajnish.mishra@skhms.com, rajnish.mishra@solidigmtechnology.com)
# basis			:	Unified script to single file for pwr and iops of all 5 metric during conistency workload duration.
# Major changes	: 
#		   	1) @Rajnish - 11/02/2022 : First version 
#

import pandas as pd
import xlsxwriter

import sys
import csv 


# assign dataset names
list_of_iops_files = ['sr_iops','sw_iops','rr_iops','rw_iops','mix_iops']
list_of_pwr_files = ['128KB Sequential Read QD128','128KB Sequential Write QD128','4KB Random Read QD512','4KB Random Write QD512','4KB Random 70_30 QD512']

iops_header_name = ['time (msec)', 'iops']
pwr_header_name = ['time (sec)', 'max', 'avg', 'min']

all_pwr_file_name = 'daily_pwr_consist.csv'

# create empty list
dataframes_list_all_iops = []

dataframes_list_all_pwr = []
dataframes_list_rr_iops = []

temp_df_all = pd.DataFrame()
temp_df_sum = pd.DataFrame()

##############################
OUT_F_1SEC = "pwr_1s.csv"
OUT_F_SUMMARY = "pwr_summary.csv"
INTERVAL_1SEC = 16 # 10000000/65536 = 16
CURRENT_SEC_LIMIT = 250 #Current data collection duration = 251 sec


def pwr_conversion(IN_F):
    '''
    if (len(sys.argv) != 2):
        print("Usage: pwr_conversion.py input_file_name")
    else:

        IN_F = sys.argv[1]
        print('Input File=' + IN_F)
    #    data = pd.read_csv(IN_F)
    '''


    OUT_F_1SEC = "pwr_1s.csv"
    OUT_F_SUMMARY = "pwr_summary.csv"
    INTERVAL_1SEC = 16 # 10000000/65536 = 16
    CURRENT_SEC_LIMIT = 250 #Current data collection duration = 251 sec

    sec_count=0;
    metric_count=0;
    with open(IN_F, 'r') as file:
        csv_data = csv.reader(file, delimiter=',')
        for attributes in csv_data:
            if (not attributes[0].isnumeric() and attributes[0] != 'C' ): #Workload Name
                print(attributes[0]);
                out_f = open(attributes[0]+'.csv', 'w')
                out_f_s = open(attributes[0]+'_summary.csv', 'w')
                interval_start=0
                sum = 0 
                max_metric = 0 
                min_metric = 999999
                avg_metric = 0
                out_f.write('Time (sec), Max, Avg, Min\n')
            else: # number
                attr_num = [eval(i) for i in attributes]

                if (attr_num[0] == 0): #data interval_start found for this metric
                 interval_start=1
                 interval_cnt=0;
                 max = attr_num[1] 
                 min = attr_num[1]
                 avg = 0
                 sum = attr_num[1] 
                 sec_count = 0;
                 if (interval_start == 0) : #data interval_start found for this metric
                    interval_start = 1

                elif (attr_num[0] > 0 ): #metric power
                 if (interval_start == 1): #continuous calculation for this metric
#                   print(interval_cnt, attr_num)
                    sum = sum + attr_num[1]
                    if attr_num[1] > max:
                        max = attr_num[1]
                    if attr_num[1] < min:
                        min = attr_num[1];
                    interval_cnt = interval_cnt + 1
                    if (interval_cnt > INTERVAL_1SEC): #data end for 1sec
                        sec_count = sec_count + 1;
                        avg = float (sum / interval_cnt)
                        out_line = "{:4d}, {:4f}, {:4f}, {:4f} \n".format(sec_count, max, avg, min)
                        print(out_line)
                        out_f.write(out_line)
                        interval_cnt = 0
                        sum = 0 
                        if (max_metric < max):
                            max_metric = max
                        if (min_metric > min):
                            min_metric = min
                        avg_metric = avg_metric + avg

                        if (sec_count > CURRENT_SEC_LIMIT):  #End of the metric
                            avg_metric = float (avg_metric / CURRENT_SEC_LIMIT)
                            out_line = "{:4f}, {:4f}, {:4f} \n".format(max_metric, avg_metric, min_metric)
                            out_f_s.write(out_line)
    out_f.close()
    out_f_s.close()



pwr_conversion (all_pwr_file_name)

########################




# append datasets into the list

for i in range(len(list_of_pwr_files)):
    temp_df = pd.read_csv(list_of_pwr_files[i]+'.csv')
#    print(temp_df)
    dataframes_list_all_pwr.append(temp_df)




for i in range(len(list_of_iops_files)):
    if ( (list_of_iops_files[i] == 'sr_iops') or (list_of_iops_files[i] == 'sw_iops') ):  
        temp_df = pd.read_csv(list_of_iops_files[i]+'.1'+'.log', delimiter=',', header=None)
        #print(temp_df)
        dataframes_list_all_iops.append(temp_df)

for i in range(1 , 9):
    temp_df = pd.read_csv('rr_iops.'+str(i)+'.log', delimiter=',', header=None)
    #print(temp_df)
    #print(temp_df.loc[:, '1':'1'])
    temp_df_all[i]= temp_df.loc[:, '1':'1']
    dataframes_list_rr_iops.append(temp_df)

#sum all the iops from all files data
temp_df_all = temp_df_all.sum(axis = 1)

#print(temp_df_all)

temp_df_sum[0]= dataframes_list_rr_iops[0].loc[:, '0':'0']
temp_df_sum[1]= temp_df_all

#print(temp_df_sum)
dataframes_list_all_iops.append(temp_df_sum)


temp_df_all = pd.DataFrame()
temp_df_sum = pd.DataFrame()
for i in range(1 , 9):
    temp_df = pd.read_csv('rw_iops.'+str(i)+'.log', delimiter=',', header=None)
    #print(temp_df)
    #print(temp_df.loc[:, '1':'1'])
    temp_df_all[i]= temp_df.loc[:, '1':'1']
    dataframes_list_rr_iops.append(temp_df)

#sum all the iops from all files data
temp_df_all = temp_df_all.sum(axis = 1)

#print(temp_df_all)

temp_df_sum[0]= dataframes_list_rr_iops[0].loc[:, '0':'0']
temp_df_sum[1]= temp_df_all

#print(temp_df_sum)
dataframes_list_all_iops.append(temp_df_sum)


temp_df_all = pd.DataFrame()
temp_df_sum = pd.DataFrame()
for i in range(1 , 9):
    temp_df = pd.read_csv('mix_iops.'+str(i)+'.log', delimiter=',', header=None)
    #print(temp_df)
    #print(temp_df.loc[:, '1':'1'])
    temp_df_all[i]= temp_df.loc[:, '1':'1']
    dataframes_list_rr_iops.append(temp_df)

#sum all the iops from all files data
temp_df_all = temp_df_all.sum(axis = 1)

#print(temp_df_all)

temp_df_sum[0]= dataframes_list_rr_iops[0].loc[:, '0':'0']
temp_df_sum[1]= temp_df_all

#print(temp_df_sum)
dataframes_list_all_iops.append(temp_df_sum)

# Create a Pandas Excel writer using XlsxWriter as the engine.
writer = pd.ExcelWriter('pwr_consist_iops_summary.xlsx', engine='xlsxwriter')


# Write each dataframe to a different worksheet.
for i in range(len(dataframes_list_all_pwr)):
    dataframes_list_all_pwr[i].to_excel(writer, sheet_name=list_of_pwr_files[i],  index=False, header=pwr_header_name)


# Write each dataframe to a different worksheet.
for i in range(len(dataframes_list_all_iops)):
    dataframes_list_all_iops[i].loc[:, '0':'1'].to_excel(writer, sheet_name=list_of_iops_files[i],  index=False, header=iops_header_name)



# Close the Pandas Excel writer and output the Excel file.
writer.save()