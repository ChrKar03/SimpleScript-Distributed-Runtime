class Label:
	def __init__(self, name, line, file, pos):
		self.name = name
		self.line = line
		self.pos = pos
		self.file = file

	def get_name(self):
		return self.name

	def get_line(self):
		return self.line

	def get_pos(self):
		return self.pos

def find_label(label_list, name):
	for label in label_list:
		if label.get_name() == name:
			return label
	return None

def add_label(label_list, name, line, file, pos):
	if find_label(label_list, name) == None:
		label_list.append(Label(name, line, file, pos))