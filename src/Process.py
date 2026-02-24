from src.Interpreter import *

class Process:
	def __init__(self, group_id, ip, port):
		self.interpreters = []
		self.group_id = group_id
		self.threads = 0
		self.thrd_list = []
		self.buffer = {}
		self.ip = ip
		self.port = port
		self.saved_inter = []

	def get_interpreters(self):
		return self.interpreters

	def get_id(self):
		return str(self.group_id)

	def get_ip(self):
		return self.ip

	def get_port(self):
		return self.port

	def set_ip(self, ip):
		self.ip = ip

	def set_port(self, port):
		self.port = port

	def get_threads(self):
		return self.threads

	def add(self, args, code, thr_id):
		if code != None:
			file = open(args[0][0], "w")
			file.write(code)
			file.close()
			self.interpreters.append(Interpreter(thr_id, self.group_id, self.ip, self.port, len(args[0]), args[0]))
			self.thrd_list.append(thr_id)
			self.buffer[thr_id] = []
			self.threads += 1
		else:
			for arg in args:
				self.interpreters.append(Interpreter(self.threads, self.group_id, self.ip, self.port, len(arg.split(" ")), arg.split(" ")))
				self.thrd_list.append(self.threads)
				self.buffer[self.threads] = []
				self.threads += 1

	def set(self, th_id, line, pos, sl_time, var_list, label_list, snd):
		for interpreter in self.saved_inter:
			if interpreter.get_id() == str(th_id):
				self.thrd_list.append(th_id)
				self.interpreters.append(interpreter)
				self.saved_inter.remove(interpreter)
				interpreter.set(line, pos, sl_time, var_list, label_list, snd)
				return

		for interpreter in self.interpreters:
			if int(interpreter.get_id()) == th_id:
				interpreter.set(line, pos, sl_time, var_list, label_list, snd)
				return

	def migrate(self, thr_id):
		for interpreter in self.interpreters:
			if interpreter.get_id() == thr_id:
				self.interpreters.remove(interpreter)
				if interpreter.get_ip() == self.ip:
					self.saved_inter.append(interpreter)
				self.thrd_list.remove(int(thr_id))
				self.threads -= 1
				return str(self.group_id) + " " + interpreter.pack()

	def run(self, msg):
		if msg != None:
			msg = msg.split(" ", 1)
			if int(msg[0]) not in self.buffer:
				self.buffer[int(msg[0])] = []
			self.buffer[int(msg[0])].append(msg[1:])

		for interpreter in list(self.interpreters):
			m = None
			if len(self.buffer[int(interpreter.get_id())]) != 0:
				m = self.buffer[int(interpreter.get_id())][0]
				if m == []:
					m = None
			r, msg, status = interpreter.run(m)

			if m != None and msg != m:
				self.buffer[int(interpreter.get_id())].remove(m)
			elif m != None and msg == m:
				msg = None

			if msg != None:
				if int(msg[0]) in self.thrd_list:
					self.buffer[int(msg[0])].append(msg[1:])
				else:
					return 1, msg, status

			if r == 0:
				self.interpreters.remove(interpreter)
				self.threads -= 1
				if self.threads == 0:
					return 0, None, status
		return 1, None, status