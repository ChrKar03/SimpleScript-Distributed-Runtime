from Process import *
from Network import *
from threading import *

class Environment:
	def __init__(self, ip, port):
		self.processes = []
		self.group_id = 0
		self.ip = ip
		self.port = port
		self.network = Network(ip, port)
		self.pending = []
		self.runLock = Lock()
		self.sh_flag = False

		Thread(target=self.run).start()
		Thread(target=self.automigrate).start()

	def lck(self):
		self.runLock.acquire()

	def rls(self):
		self.runLock.release()

	# argv[0] = script_name, argv[1] = script_args
	def add(self, args):
		self.runLock.acquire()
		p = Process(self.group_id, self.ip, self.port)
		p.add(args, None, None)
		self.processes.append(p)
		self.group_id += 1
		self.runLock.release()

	# This function will run all processes in the enviroment
	def run(self):
		while True:
			found = False
			if self.sh_flag:
				break
			if self.network.thereISkey():
				key = self.network.get_new_key()
				msg = self.network.get_buffer(key)
				ip = key[0][0]
				port = key[0][1]
				proc_id = key[1]

				msg = msg.split(" ", 4)
				fname = msg[0]
				size = int(msg[1])
				thr_id = int(msg[2])
				argc = int(msg[3])
				msg = msg[4].split(" ", argc)
				argv = [msg[i] for i in range(argc)]
				msg = msg[argc].split(" ", 4)
				line = int(msg[0])
				pos = int(msg[1])
				sl_time = float(msg[2])

				var_list_len = int(msg[3])
				msg = msg[4]
				msg = msg.split(" ", var_list_len * 3)
				var_list = [msg[i] for i in range(var_list_len * 3)]
				msg = msg[(var_list_len * 3)].split(" ", 1)
				label_list_len = int(msg[0])
				msg = msg[1].split(" ", label_list_len * 3)
				label_list = [msg[i] for i in range(label_list_len * 3)]

				msg = msg[(label_list_len * 3)].split(" ", 1)
				snd = msg[0]
				code = msg[1]

				self.runLock.acquire()
				for proc in self.processes:
					if ((proc.get_ip(), proc.get_port()), proc.get_id()) == key:
						proc.set(thr_id, line, pos, sl_time, var_list, label_list, snd)
						self.network.buffer_delete(key)
						self.network.proc_locate_delete((proc_id, str(thr_id)))
						self.network.msg_delete(key)
						found = True
						break

				if not found:
					process = Process(proc_id, ip, port)
					process.add([argv], code, thr_id)
					process.set(thr_id, line, pos, sl_time, var_list, label_list, snd)
					self.processes.append(process)
					self.group_id += 1
				self.runLock.release()

			kill = self.network.get_kill()
			while kill is not None:
				self.runLock.acquire()
				for process in list(self.processes):
					if (process.get_ip(), process.get_id()) == kill:
						self.processes.remove(process)
						self.group_id -= 1
						break
				kill = self.network.get_kill()

			sleep_needed = False
			self.runLock.acquire()
			for i in range(4):
				for process in list(self.processes):
					msg = self.network.get_msg(((process.get_ip(), process.get_port()), process.get_id()))
					r, msg, status = process.run(msg)

					if (status == "SND" or status == "RCV") and ((process.get_ip(), process.get_port()), process.get_id()) not in self.pending:
						# print("Adding process to pending list")
						self.pending.append((((process.get_ip(), process.get_port())), process.get_id()))
					elif status == "DONE" and ((process.get_ip(), process.get_port()), process.get_id()) in self.pending:
							# print("Removing process from pending list")
							self.pending.remove(((process.get_ip(), process.get_port()), process.get_id()))
							sleep_needed = True

					if msg != None:
						self.network.tcp_snd((process.get_ip(), process.get_port()), msg, "msg", (process.get_id(), msg[0]), (process.get_ip(), process.get_port()))

					if r == 0:
						self.processes.remove(process)
						self.group_id -= 1
			self.runLock.release()
			if sleep_needed:
				time.sleep(1)
			time.sleep(0.01)

		print("Shutting down run")

	# argv[0] = proc_ip, argv[1] = process_id, argv[2] = thread_id, argv[3] = ip, argv[4] = port
	def migrate(self, args):
		while ((args[0], 8080), args[1]) in self.pending:
			continue

		for process in self.processes:
			if process.get_ip() == args[0] and process.get_id() == args[1]:
				msg = process.migrate(args[2])
				if process.get_threads() == 0:
					self.processes.remove(process)
					self.group_id -= 1
				self.network.tcp_snd((args[3], int(args[4])), msg, "migrate", (args[1], args[2]), (process.get_ip(), process.get_port()))
				break

	def automigrate(self):
		while True:
			if self.sh_flag:
				break

			load = 0
			for process in self.processes:
				load += process.get_threads()

			self.network.set_load(load)
			peers = self.network.get_multi_msg()
			if peers != None:
				peers = sorted(peers, key=lambda x: x[1])
				for i in range(len(peers)):
					if load > 1 and peers[i][1] < load:
						if len(self.processes) > 0:
							print(f"Automigrating process {self.processes[0].get_id()} to {peers[i][0]} with load {peers[i][1]}")
							self.migrate([self.processes[0].get_ip(), self.processes[0].get_id(), self.processes[0].get_interpreters()[0].get_id(), peers[i][0], 8080])
			time.sleep(1)

		print("Shutting down automigrate")

	def shutdown(self):
		peers = self.network.get_multi_msg()
		target = None
		if peers is not None and len(peers) > 0:
			peers = sorted(peers, key=lambda x: x[1])
			target = peers[0]

		for process in list(self.processes):
			if process.get_threads() == 0:
				self.processes.remove(process)
				self.group_id -= 1
				continue

			if target is not None:
				for interpreter in process.get_interpreters():
					msg = process.migrate(interpreter.get_id())
					self.network.tcp_snd((target[0], 8080), msg, "migrate", (process.get_id(), interpreter.get_id()), (process.get_ip(), process.get_port()))

			self.processes.remove(process)
			self.group_id -= 1

		while len(self.processes) != 0:
			print(len(self.processes))
			time.sleep(1)

		self.network.close()
		print("Shutting down enviroment")


def main():
	env = Environment(sys.argv[1], int(sys.argv[2]))
	while True:
		command = input("Enter command: ")
		if command == "exit":
			break
		elif command == "list":
			if len(env.processes) == 0:
				print("No processes running")
			else:
				print("IP_holder\tProc_id\tInterp_id\tScript_name")
				env.lck()
				for process in env.processes:
					interp = process.get_interpreters()
					for i in interp:
						print(process.get_ip() + "\t" + process.get_id() + "\t" + i.get_id() + "\t\t" + i.get_name())
				env.rls()
			continue
		elif command == "shutdown":
			# We need to ensure that all processes are killed before shutting down and that we have informed other enviroments to
			# reroute their messages to the new host enviroment that executes threir processes
			env.sh_flag = True
			env.shutdown()
			exit(0)

		command = command.split(" ", 1)
		if command[0] == "run":
			env.add(command[1].split(" || "))
		elif command[0] == "kill":
			command = command[1].split()
			found = False
			env.lck()
			for process in list(env.processes):
				if process.get_id() == command[0]:
					env.processes.remove(process)
					env.group_id -= 1
					found = True
					break
			env.rls()
			host = env.network.find_process_host(command[0])
			if host is not None:
				env.network.send_kill(host, command[0])
			else:
				print("Process not found locally or in known locations")
		elif command[0] == "migrate":
			env.migrate(command[1].split())

if __name__ == '__main__':
	main()