class Variable:
	def __init__(self, name, type, value):
		self.name = name
		self.type = type
		self.value = value

	def get_name(self):
		return self.name

def find_var(var_list, name):
	for var in var_list:
		if var.get_name() == name:
			return var
	return None

def add_var(var_list, name, type, value):
	if find_var(var_list, name) == None:
		var_list.append(Variable(name, type, value))
	return

def update_var(var_list, name, value, type):
	for var in var_list:
		if var.get_name() == name:
			var.value = value
			var.type = type
			return