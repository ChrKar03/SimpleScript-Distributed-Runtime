from socket import *
import struct
from threading import Thread
import time

load = [0]
mbuff = []
ip4 = None
terminate = [False]

MULTI_IP = "224.0.0.1"
MULTI_PORT = 5005

multi = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP)
multi.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
multi.bind(('', MULTI_PORT))
group = inet_aton(MULTI_IP)
mreq = struct.pack('4sL', group, INADDR_ANY)
multi.setsockopt(IPPROTO_IP, IP_ADD_MEMBERSHIP, mreq)
multi.settimeout(1)

s = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP)
s.setsockopt(IPPROTO_IP, IP_MULTICAST_TTL, 20)

class Network:
	def __init__(self, ip, port):
		global ip4
		ip4 = ip
		self.ip = ip
		self.port = port

		self.rcv = socket(AF_INET, SOCK_STREAM)
		self.rcv.bind((ip, port))
		self.rcv.listen(5)

		self.msg = {}
		self.buffer = {}
		self.proc_locate = {}

		self.new_key = []
		self.kill_queue = []

		Thread(target=self.tcp_rcv).start()
		Thread(target=mult).start()

	def set_load(self, ld):
		global load
		load[0] = ld

	def get_new_key(self):
		if len(self.new_key) == 0:
			return None

		return self.new_key.pop(0)

	def thereISkey(self):
		return len(self.new_key) != 0

	def get_msg(self, key):
		if key not in self.msg:
			return None
		if len(self.msg[key]) == 0:
			return None

		return self.msg[key].pop(0)

	def get_buffer(self, key):
		if key not in self.buffer:
			return None
		if len(self.buffer[key]) == 0:
			return None

		return self.buffer[key].pop(0)

	def close(self):
		global terminate
		terminate[0] = True

	def tcp_rcv(self):
		self.rcv.listen(5)
		while True:
			if terminate[0]:
				break
			try:
				new_s, addr = self.rcv.accept()
				Thread(target=self.handle_client, args=(new_s, )).start()
			except:
				continue

	def proc_locate_delete(self, proc_id):
		self.proc_locate[proc_id] = None

	def buffer_delete(self, key):
		del self.buffer[(key)]

	def msg_delete(self, key):
		if key in self.msg:
			Thread(target=self.__msg_delete, args=(key, )).start()

	def __msg_delete(self, key):
		while len(self.msg[key]) != 0:
			pass

		del self.msg[key]

	def handle_client(self, new_s):
		try:
			while True:
				data = new_s.recv(1024)
				if not data:
					break
				print(data)
				protocol, data = data.decode().split(" ", 1)
				if protocol == "update":
					proc_id, thrd_id, data = data.split(" ", 2)
					self.proc_locate[(proc_id, thrd_id)] = (data, 8080)
				elif protocol == "msg":
					proc_id, rcv, thrd_id, data = data.split(" ", 3)
					if (proc_id, thrd_id) in self.proc_locate:
						s = socket(AF_INET, SOCK_STREAM)
						s.connect(self.proc_locate[(proc_id, thrd_id)])
						s.send(("msg " + str(proc_id) + " " + str(rcv) + " " + str(thrd_id) + " " + data).encode())
						s.close()
					else:
						data = thrd_id + " " + data
						rcv = (rcv, 8080)
						if (rcv, proc_id) not in self.msg:
							self.msg[(rcv, proc_id)] = []
						self.msg[(rcv, proc_id)].append(data)
				elif protocol == "migrate":
					rcv, proc_id, data = data.split(" ", 2)
					rcv = (rcv, 8080)
					if (rcv, proc_id) not in self.buffer:
						self.buffer[(rcv, proc_id)] = []
						self.new_key.append((rcv, proc_id))
					self.buffer[(rcv, proc_id)].append(data)
				elif protocol == "kill":
					rcv, proc_id = data.split(" ", 1)
					self.kill_queue.append((rcv, proc_id))
		except:
			pass
		finally:
			new_s.close()

	def tcp_snd(self, addr, msg, protocol, prc_id, env_addr):
		if addr == (self.ip, self.port):
			addr = self.proc_locate[prc_id]

		c = socket(AF_INET, SOCK_STREAM)
		c.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
		c.bind((self.ip, 0))
		c.connect(addr)

		if protocol == "msg":
			c.send(("msg " + str(prc_id[0]) + " " + str(env_addr[0]) + " " + " ".join(msg)).encode())
		elif protocol == "migrate":
			c.send(("migrate " + str(env_addr[0]) + " " + msg).encode())
			if env_addr[0] == self.ip:
				self.proc_locate[prc_id] = addr
			else:
				s = socket(AF_INET, SOCK_STREAM)
				s.connect(env_addr)
				s.send(("update " + str(prc_id[0]) + " " + str(prc_id[1]) + " " + str(addr[0])).encode())
				s.close()
		c.close()

	def get_multi_msg(self):
		global mbuff
		if len(mbuff) == 0:
			return None

		q = mbuff
		mbuff = []
		return q

	def get_kill(self):
		if len(self.kill_queue) == 0:
			return None
		return self.kill_queue.pop(0)

	def find_process_host(self, proc_id):
		for key, loc in self.proc_locate.items():
			if str(key[0]) == str(proc_id) and loc is not None:
				return loc
		return None

	def send_kill(self, addr, proc_id):
		c = socket(AF_INET, SOCK_STREAM)
		c.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
		c.bind((self.ip, 0))
		c.connect(addr)
		c.send(f"kill {self.ip} {proc_id}".encode())
		c.close()

def mult():
	while terminate[0] == False:
		try:
			data, addr = multi.recvfrom(1024)
			if not data:
				continue
			else:
				data = data.decode()
				if data == "ANYONE":
					s.sendto(("HERE " + ip4 + " " + str(load[0])).encode(), (MULTI_IP, MULTI_PORT))
				else:
					data = data.split()
					if data[1] == ip4:
						continue
					mbuff.append((data[1], int(data[2])))
		except timeout:
			pass
		s.sendto("ANYONE".encode(), (MULTI_IP, MULTI_PORT))
		time.sleep(1)
	s.close()
	multi.close()