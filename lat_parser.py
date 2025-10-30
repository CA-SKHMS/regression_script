# Copyright (c)  Solidigm Technology Inc.  All rights reserved.
#
#
# File			:	lat_parser.py
# version		:	v1.0
# date			:	11/15/2022
# author		:	Anthony Choy @Competitive Analysis (anthony.choy@skhms.com)
# basis			:	Parser for latency vendor unique command output
# Major changes	: 
#		   	1) @Yi Tong, @Anthony Choy - 11/15/2022 : Carried over from old regression script
#

import re
filename = 'latency_tracker_qos.log'
lengths = [32, 31, 31, 1, 1, 1]
sizes = [32, 1000, 32000, 32000, 32000, 32000]
qosArr = [2, 3, 4, 5, 6, 7, 8, 9]

def parse(buf):
		buckets = []
		for line in buf:
				if line.startswith('Bucket '):
						val = re.match( r'Bucket\s+.*:\s+(\d+)', line).groups()[0]
						buckets.append(int(val))
		return buckets


def logHelper(bucketSize, buckets, totalCnt):
		if totalCnt == 0:
				return [0] * 10
		cnt = 0
		qos = []
		for i, x in enumerate(buckets):
				cnt += x
				while float(cnt) / float(totalCnt) > 1.0 - 1.0/(10.0**(len(qos)+2)):
						qos.append(bucketSize[i])
		return qos


def log(name, buckets, f):
		bucketSize = []
		prev = 0
		for length, size in zip(lengths, sizes):
				for _ in range(length):
						bucketSize.append(prev + size)
						prev += size

		readCnt = sum(buckets[:len(bucketSize)])
		writeCnt = sum(buckets[len(bucketSize):])
		readQos = logHelper(bucketSize, buckets[:len(bucketSize)], readCnt)
		writeQos = logHelper(bucketSize, buckets[len(bucketSize):], writeCnt)
		print(name, readCnt, writeCnt, readQos, writeQos)
		avg = [name, 'avg']
		if readCnt:
				avg.append(sum(bucketSize[i]*x for i, x in enumerate(buckets[:len(bucketSize)]))//readCnt)
		else:
				avg.append(0)
		if writeCnt:
				avg.append(sum(bucketSize[i]*x for i, x in enumerate(buckets[len(bucketSize):]))//writeCnt)
		else:
				avg.append(0)
		f.write(','.join([str(x) for x in avg])+'\n')

		for i, (r, w) in enumerate(zip(readQos, writeQos)):
				if (i+2) in qosArr:
						f.write("%s,%d-nines,%d,%d\n"%(name,i+2, r, w))

def main():
		prev = []
		with open('lat2QoS.csv', 'w') as f:
				with open(filename, 'r') as rf:
						lines = [x.strip() for x in rf.readlines()]
						i = 0
						while i < len(lines):
								buf = []
								if lines[i].startswith('-') and lines[i].endswith('-'):
										name = lines[i].replace('-', '').replace(' ', '')
										if name:
												i += 1
												while i < len(lines) and (not lines[i].startswith('-') or not lines[i].endswith('-') or not lines[i].replace('-', '').strip() or 'Group' in lines[i]):
														buf.append(lines[i])
														i += 1
												buckets = parse(buf)
												if prev:
														diff_buckets = [x - y for x, y in zip(buckets, prev)]
												else:
														diff_buckets = buckets
												prev = buckets
												log(name, diff_buckets, f)
								else:
										i += 1

main()