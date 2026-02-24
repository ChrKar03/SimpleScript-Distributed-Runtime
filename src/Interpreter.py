import sys
import time
import re
from math import *
from Variable import *
from Label import *

class Interpreter:
	def __init__(self, th_id, group_id, ip, port, argc, argv):
		if len(argv) != 0:
			self.fname = argv[0]
			self.var_list = []
			self.label_list = []
			self.th_id = th_id
			self.argc = argc
			self.argv = argv
			self.line = 0
			self.pos = 0
			self.sl_time = 0
			self.group_id = group_id
			self.snd = 1
			self.ip = ip
			self.port = port

			try:
				self.file = open(self.fname, "r")
			except:
				print("(thread id: " + str(self.group_id) + "." + str(self.th_id) + "): " + "Error: Could not open file")
				return 0, None, "ERROR"

			line = self.parser()
			if line[0] != "#SIMPLESCRIPT\n":
				print("(thread id: " + str(self.group_id) + "." + str(self.th_id) + "): " + "Error: Invalid file format")
				return 0, None, "ERROR"

			self.position()

			for i in range(argc):
				if argv[i].isdigit():
					add_var(self.var_list, "$argv" + str(i), "int", int(argv[i]))
				else:
					add_var(self.var_list, "$argv" + str(i), "string", argv[i])

			add_var(self.var_list, "$argc", "int", argc)

	def get_name(self):
		return self.fname

	def get_id(self):
		return str(self.th_id)

	def get_group_id(self):
		return str(self.group_id)

	def get_ip(self):
		return self.ip

	def get_port(self):
		return self.port

	def position(self):
		self.pos = self.file.tell()

	def parser(self):
		self.line += 1
		return self.file.readline().split(" ", 1)

	def set_cursor(self, label):
		self.line = find_label(self.label_list, label).line
		self.file.seek(find_label(self.label_list, label).pos)

	def print_con(self, text):
		pattern = r'(\$[a-zA-Z_][a-zA-Z_0-9]*|"[^"]*"|[^"\s]+)'
		parts = re.findall(pattern, text)
		i = 0
		for _ in parts:
			if i >= len(parts):
				break
			while True:
				if i >= len(parts):
					break
				if parts[i] == "":
					parts.remove(parts[i])
				elif parts[i][0] == "$":
					var = find_var(self.var_list, parts[i])
					if var == None:
						print("1Error: Invalid variable")
						return 0, None, "ERROR"
					parts[i] = str(var.value)
					i += 1
					break
				else:
					parts[i] = parts[i].replace('"', '')
					i += 1
					break
		print("(thread id: " + str(self.group_id) + "." + str(self.th_id) + "): " + "".join(parts) + "\n")

	def sleep_con(self, arg):
		if time.time() < self.sl_time:
			time.sleep(1)
			self.file.seek(self.pos)
			return 1, arg, "DONE"

		self.sl_time = 0

	def run(self, arg):
		if self.snd == 0:
			if arg != None and arg == ["1"]:
				self.snd = 1
				arg = None
			else:
				return 1, arg, "DONE"
		self.position()
		line = self.parser()
		if line[0] == "\n":
			return 1, arg, "DONE"
		elif line[0][0] == "#":
			if find_label(self.label_list, line[0]) == None:
				add_label(self.label_list, line[0], self.line, self.file, self.pos)
			line = line[1].split(" ", 1)
		if line[0] == "SET":
			line = line[1].split()
			if find_var(self.var_list, line[0]) == None:
				if line[1][0] == "$":
					var = find_var(self.var_list, line[1].strip("\n"))
					add_var(self.var_list, line[0], var.type, var.value)
				elif line[1][0] == "\"":
					add_var(self.var_list, line[0], "string", line[1].strip("\n").replace('"', ''))
				else:
					add_var(self.var_list, line[0], "int", int(line[1].strip("\n")))
			else:
				if line[1][0] == "$":
					var = find_var(self.var_list, line[1].strip("\n"))
				elif line[1][0] == "\"":
					var = Variable(None, "string", line[1].strip("\n").replace('"', ''))
				else:
					var = Variable(None, "int", int(line[1].strip("\n")))
				update_var(self.var_list, line[0], var.value, var.type)
		elif line[0] == "ADD":
			line = line[1].split()
			if line[1][0] == "$":
				var1 = find_var(self.var_list, line[1])
			else:
				var1 = Variable(None, "int", int(line[1]))
			if line[2][0] == "$":
				var2 = find_var(self.var_list, line[2].strip("\n"))
			else:
				var2 = Variable(None, "int", int(line[2]))
			if var1 == None or var2 == None:
				print("2Error: Invalid variable")
				return 0, None, "ERROR"
			if find_var(self.var_list, line[0]) != None:
				update_var(self.var_list, line[0], int(var1.value) + int(var2.value), "int")
			else:
				add_var(self.var_list, line[0], "int", int(var1.value) + int(var2.value))
		elif line[0] == "SUB":
			line = line[1].split()
			if line[1][0] == "$":
				var1 = find_var(self.var_list, line[1])
			else:
				var1 = Variable(None, "int", int(line[1]))
			if line[2][0] == "$":
				var2 = find_var(self.var_list, line[2].strip("\n"))
			else:
				var2 = Variable(None, "int", int(line[2]))
			if var1 == None or var2 == None:
				print("3Error: Invalid variable")
				return 0, None, "ERROR"
			if find_var(self.var_list, line[0]) != None:
				update_var(self.var_list, line[0], int(var1.value) - int(var2.value), "int")
			else:
				add_var(self.var_list, line[0], "int", int(var1.value) - int(var2.value))
		elif line[0] == "MUL":
			line = line[1].split()
			if line[1][0] == "$":
				var1 = find_var(self.var_list, line[1])
			else:
				var1 = Variable(None, "int", int(line[1]))
			if line[2][0] == "$":
				var2 = find_var(self.var_list, line[2].strip("\n"))
			else:
				var2 = Variable(None, "int", int(line[2]))
			if var1 == None or var2 == None:
				print("4Error: Invalid variable")
				return 0, None, "ERROR"
			if find_var(self.var_list, line[0]) != None:
				update_var(self.var_list, line[0], int(var1.value) * int(var2.value), "int")
			else:
				add_var(self.var_list, line[0], "int", int(var1.value) * int(var2.value))
		elif line[0] == "DIV":
			line = line[1].split()
			if line[1][0] == "$":
				var1 = find_var(self.var_list, line[1])
			else:
				var1 = Variable(None, "int", int(line[1]))
			if line[2][0] == "$":
				var2 = find_var(self.var_list, line[2].strip("\n"))
			else:
				var2 = Variable(None, "int", int(line[2]))
			if var1 == None or var2 == None:
				print("5Error: Invalid variable")
				return 0, None, "ERROR"
			if find_var(self.var_list, line[0]) != None:
				update_var(self.var_list, line[0], floor(int(var1.value) / int(var2.value)), "int")
			else:
				add_var(self.var_list, line[0], "int", floor(int(var1.value) / int(var2.value)))
		elif line[0] == "MOD":
			line = line[1].split()
			if line[1][0] == "$":
				var1 = find_var(self.var_list, line[1])
			else:
				var1 = Variable(None, "int", int(line[1]))
			if line[2][0] == "$":
				var2 = find_var(self.var_list, line[2].strip("\n"))
			else:
				var2 = Variable(None, "int", int(line[2]))
			if var1 == None or var2 == None:
				print("6Error: Invalid variable")
				return 0, None, "ERROR"
			if find_var(self.var_list, line[0]) != None:
				update_var(self.var_list, line[0], int(var1.value) % int(var2.value), "int")
			else:
				add_var(self.var_list, line[0], "int", int(var1.value) % int(var2.value))
		elif line[0] == "BGT":
			line = line[1].split()
			if line[0][0] == "$":
				var1 = find_var(self.var_list, line[0])
			else:
				var1 = Variable(None, "int", int(line[0]))
			if line[1][0] == "$":
				var2 = find_var(self.var_list, line[1].strip("\n"))
			else:
				var2 = Variable(None, "int", int(line[1]))
			if var1 == None or var2 == None:
				print("7Error: Invalid variable")
				return 0, None, "ERROR"
			if var1.value > var2.value:
				label_togo = line[2].strip("\n")
				if find_label(self.label_list, line[2].strip("\n")) == None:
					while True:
						self.position()
						line = self.parser()
						if line == "" or line[0] == "RET":
							print("8Error: Invalid label")
							return 0, None, "ERROR"
						elif line[0] == label_togo:
							self.file.seek(self.pos)
							break
						elif line[0][0] == "#":
							if find_label(self.label_list, line[0]) == None:
								add_label(self.label_list, line[0], self.line, self.file, self.pos)
				else:
					self.set_cursor(label_togo)
		elif line[0] == "BGE":
			line = line[1].split()
			if line[0][0] == "$":
				var1 = find_var(self.var_list, line[0])
			else:
				var1 = Variable(None, "int", int(line[0]))
			if line[1][0] == "$":
				var2 = find_var(self.var_list, line[1].strip("\n"))
			else:
				var2 = Variable(None, "int", int(line[1]))
			if var1 == None or var2 == None:
				print("9Error: Invalid variable")
				return 0, None, "ERROR"
			if var1.value >= var2.value:
				label_togo = line[2].strip("\n")
				if find_label(self.label_list, line[2].strip("\n")) == None:
					while True:
						self.position()
						line = self.parser()
						if line == "" or line[0] == "RET":
							print("10Error: Invalid label")
							return 0, None, "ERROR"
						elif line[0] == label_togo:
							self.file.seek(self.pos)
							break
						elif line[0][0] == "#":
							if find_label(self.label_list, line[0]) == None:
								add_label(self.label_list, line[0], self.line, self.file, self.pos)
				else:
					self.set_cursor(label_togo)
		elif line[0] == "BLT":
			line = line[1].split()
			if line[0][0] == "$":
				var1 = find_var(self.var_list, line[0])
			else:
				var1 = Variable(None, "int", int(line[0]))
			if line[1][0] == "$":
				var2 = find_var(self.var_list, line[1].strip("\n"))
			else:
				var2 = Variable(None, "int", int(line[1]))
			if var1 == None or var2 == None:
				print("11Error: Invalid variable")
				return 0, None, "ERROR"
			if var1.value < var2.value:
				label_togo = line[2].strip("\n")
				if find_label(self.label_list, line[2].strip("\n")) == None:
					while True:
						self.position()
						line = self.parser()
						if line == "" or line[0] == "RET":
							print("12Error: Invalid label")
							return 0, None, "ERROR"
						elif line[0] == label_togo:
							self.file.seek(self.pos)
							break
						elif line[0][0] == "#":
							if find_label(self.label_list, line[0]) == None:
								add_label(self.label_list, line[0], self.line, self.file, self.pos)
				else:
					self.set_cursor(label_togo)
		elif line[0] == "BLE":
			line = line[1].split()
			if line[0][0] == "$":
				var1 = find_var(self.var_list, line[0])
			else:
				var1 = Variable(None, "int", int(line[0]))
			if line[1][0] == "$":
				var2 = find_var(self.var_list, line[1].strip("\n"))
			else:
				var2 = Variable(None, "int", int(line[1]))
			if var1 == None or var2 == None:
				print("13Error: Invalid variable")
				return 0, None, "ERROR"
			if var1.value <= var2.value:
				label_togo = line[2].strip("\n")
				if find_label(self.label_list, line[2].strip("\n")) == None:
					while True:
						self.position()
						line = self.parser()
						if line == "" or line[0] == "RET":
							print("14Error: Invalid label")
							return 0, None, "ERROR"
						elif line[0] == label_togo:
							self.file.seek(self.pos)
							break
						elif line[0][0] == "#":
							if find_label(self.label_list, line[0]) == None:
								add_label(self.label_list, line[0], self.line, self.file, self.pos)
				else:
					self.set_cursor(label_togo)
		elif line[0] == "BEQ":
			line = line[1].split()
			if line[0][0] == "$":
				var1 = find_var(self.var_list, line[0])
			else:
				var1 = Variable(None, "int", int(line[0]))
			if line[1][0] == "$":
				var2 = find_var(self.var_list, line[1].strip("\n"))
			else:
				var2 = Variable(None, "int", int(line[1]))
			if var1 == None or var2 == None:
				print("15Error: Invalid variable")
				return 0, None, "ERROR"
			if var1.value == var2.value:
				label_togo = line[2].strip("\n")
				if find_label(self.label_list, line[2].strip("\n")) == None:
					while True:
						self.position()
						line = self.parser()
						if line == "" or line[0] == "RET":
							print("16Error: Invalid label")
							return 0, None, "ERROR"
						elif line[0] == label_togo:
							self.file.seek(self.pos)
							break
						elif line[0][0] == "#":
							if find_label(self.label_list, line[0]) == None:
								add_label(self.label_list, line[0], self.line, self.file, self.pos)
				else:
					self.set_cursor(label_togo)
		elif line[0] == "BRA":
			label_togo = line[1].strip("\n")
			if find_label(self.label_list, line[1].strip("\n")) == None:
				while True:
					self.position()
					line = self.parser()
					if line == "" or line[0] == "RET":
						print("17Error: Invalid label")
						return 0, None, "ERROR"
					elif line[0] == label_togo:
						self.file.seek(self.pos)
						break
					elif line[0][0] == "#":
						if find_label(self.label_list, line[0]) == None:
							add_label(self.label_list, line[0], self.line, self.file, self.pos)
			else:
				self.set_cursor(label_togo)
		elif line[0] == "SLP":
			if line[1][0] == "$":
				var1 = find_var(self.var_list, line[1].strip("\n"))
			else:
				var1 = Variable(None, "int", int(line[1]))

			if var1 == None:
				print("18Error: Invalid variable")
				return 0, None, "ERROR"

			if int(var1.value) < 0:
				print("19Error: Invalid time")
				return 0, None, "ERROR"

			if int(var1.value) == 0:
				return 1, arg, "DONE"

			if self.sl_time == 0:
				self.sl_time = time.time() + int(var1.value)
			self.sleep_con(arg)
		elif line[0] == "PRN":
			self.print_con(line[1].strip("\n"))
		elif line[0] == "SND":
			self.snd = 0
			line = line[1].strip("\n")
			pattern = r'(\$[a-zA-Z_][a-zA-Z_0-9]*|"[^"]*"|[^"\s]+)'
			parts = re.findall(pattern, line)
			i = 0
			for _ in parts:
				if i >= len(parts):
					break
				while True:
					if i >= len(parts):
						break
					if parts[i] == "":
						parts.remove(parts[i])
					elif parts[i][0] == "$":
						var = find_var(self.var_list, parts[i])
						if var == None:
							print("20Error: Invalid variable")
							return 0, None, "ERROR"
						parts[i] = str(var.value)
						i += 1
						break
					else:
						parts[i] = parts[i].replace('"', '')
						i += 1
						break
			return 1, parts, "SND"
		elif line[0] == "RCV":
			line = line[1].strip("\n")
			pattern = r'(\$[a-zA-Z_][a-zA-Z_0-9]*|"[^"]*"|[^"\s]+)'
			parts = re.findall(pattern, line)
			if arg == None or len(arg) != len(parts) - 1:
				self.file.seek(self.pos)
				return 1, arg, "RCV"
			for i in range(1, len(parts)):
				if parts[i][0] == "$":
					if find_var(self.var_list, parts[i]) == None:
						if arg[i - 1].isdigit():
							add_var(self.var_list, parts[i], "int", int(arg[i - 1]))
						else:
							add_var(self.var_list, parts[i], "string", arg[i - 1])
					else:
						if arg[i - 1].isdigit():
							update_var(self.var_list, parts[i], int(arg[i - 1]), "int")
						else:
							update_var(self.var_list, parts[i], arg[i - 1], "string")
				else:
					if arg[i] != parts[i]:
						self.file.seek(self.pos)
						return 1, arg, "RCV"
			return 1, [str(find_var(self.var_list, parts[0]).value), "1"], "DONE"
		elif line[0].strip("\n") == "RET" or line == "":
			return 0, None, "FINISH"
		else:
			print("21Error: Invalid command")
			return 0, None, "ERROR"
		return 1, arg, "DONE"

	def pack(self):
		format_variable = lambda v: f" {v.name} {v.type} {v.value}"
		format_label = lambda v: f" {v.name} {v.line} {v.pos}"
		format_args = lambda v: f" {v}"
		temp = open(self.fname, "r")
		size = temp.seek(0,2)
		temp.seek(0)
		code = temp.read(size)
		temp.close()
		return str(self.fname) + " " + str(size) + " " + str(self.th_id) + " " + str(self.argc) + "".join(map(format_args, self.argv)) + " " + str(self.line) + " " + str(self.pos) + " " + str(self.sl_time) + " " + str(len(self.var_list)) + "".join(map(format_variable, self.var_list)) + " " + str(len(self.label_list)) + "".join(map(format_label, self.label_list)) + " " + str(self.snd) + " " + str(code)

	def set(self, fline, pos, sl_time, var_list, label_list, snd):
		self.line = fline
		self.pos = pos
		self.sl_time = sl_time
		self.snd = snd

		for i in range(int(len(var_list) / 3)):
			add_var(self.var_list, var_list[i * 3], var_list[i * 3 + 1], var_list[i * 3 + 2])

		# for var in self.var_list:
			# print(var.name, var.type, var.value)
		for i in range(int(len(label_list) / 3)):
			add_label(self.label_list, label_list[i * 3], int(label_list[i * 3 + 1]), self.file, int(label_list[i * 3 + 2]))

		self.file.seek(self.pos)