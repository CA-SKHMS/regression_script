# Copyright (c)  Solidigm Technology Inc.  All rights reserved.
#
#
# File			:	nvme_skh_lat-stats.py
# version		:	v1.0
# date			:	11/15/2022
# author		:	Anthony Choy @Competitive Analysis (anthony.choy@skhms.com)
# basis			:	Parser for latency vendor unique command output
# Major changes	: 
#		   	1) @Yi Tong, @Anthony Choy - 11/15/2022 : Carried over from old regression script
#

import subprocess as sub
import argparse

def exec_cmd(command):

	p = sub.Popen(command, shell=True, stdout=sub.PIPE, stderr=sub.PIPE)
	p_out, p_err = p.communicate()
	rc = p.wait()

	return p_out

def parse(log, isRead):
	content = """IO {type} Command Latency Statistics
-------------------------------------
Major Revision : {major}
Minor Revision : {minor}

Group 1 Details : Range is 0-1ms. Step is 32us. Bucket size is 8 Bytes. Total 32 buckets.
Group 2 Details : Range is 1-32ms. Step is 1ms. Bucket size is 8 Bytes. Total 31 buckets.
Group 3 Details : Range is 32ms-1s. Step is 32ms. Bucket size is 8 Bytes. Total 31 buckets.
"""
	lengths = [32, 31, 31, 1, 1, 1]

	prev = 0
	for i, length in enumerate(lengths):
		content += '\n- Group %d - \n\n' % (i + 1)
		content += ''.join(["Bucket  %d: {data[%d]}\n" % (j, prev + j) for j in range(length)])
		prev += length

	raw = []
	for i, line in enumerate(log.split('\n')):
		if len(line) > 4 and line[4] == ':':
			for x in line.split()[1:17]:
				raw.append(x)

	data = []
	for i in range(sum(lengths)):
		data.append(int(''.join(raw[8 * i + 4: 8 * i + 12][::-1]) , 16))

	return(content.format(
		type = 'Read' if isRead else 'Write',
		major = int( ''.join(raw[: 2][::-1]) , 16),
		minor = int( ''.join(raw[2: 4][::-1]) , 16),
		data = data
		))

def main(args):
	try:
		if args.read or not args.write:
			log = exec_cmd("nvme get-log -i %s -l 1024 %s" % ('0xF1', args.device))
			print(parse(log, True))
		if args.write:
			log = exec_cmd("nvme get-log -i %s -l 1024 %s" % ('0xF2', args.device))
			print(parse(log, False))
	except:
		print('Not able to get latency information with nvme get-log command.')


if __name__ == "__main__":
	parser = argparse.ArgumentParser()
	parser.add_argument('device', type=str, default='/dev/nvme0n1',
		help='Device to test.  e.g. /dev/nvme0n1')
	parser.add_argument('--write', action='store_true',
		help='Provide Write latency track.')
	parser.add_argument('--read', action='store_true',
		help='Provide Read latency track. (Default)')
	main(parser.parse_args())



