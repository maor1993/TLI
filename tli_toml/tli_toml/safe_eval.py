# safe_eval.py
# Written by: Maor Malka
# Purpose: a safe version of eval which will only allow the basic operations to run.

import ast
import operator
import math

# TODO: prove that this is safe
def clog2(x):
    return int(math.ceil(math.log2(x)))

class SafeEvaluator(ast.NodeVisitor):
    def __init__(self, variables):
        self.variables = variables
        self.operators = {
            ast.Add: operator.add,
            ast.Sub: operator.sub,
            ast.Mult: operator.mul,
            ast.Div: operator.truediv,
            ast.FloorDiv: operator.floordiv,
            ast.Mod: operator.mod,
            ast.Pow: operator.pow,
            ast.LShift: operator.lshift,
            ast.RShift: operator.rshift,
            ast.BitAnd: operator.and_,
            ast.BitOr: operator.or_ ,
            ast.BitXor: operator.xor,
        }
        self.functions = {
            'ceil': math.ceil,
            'floor': math.floor,
            'clog2': clog2
        }

    def visit_BinOp(self, node):
        left = self.visit(node.left)
        right = self.visit(node.right)
        op_type = type(node.op)
        if op_type in self.operators:
            return self.operators[op_type](left, right)
        else:
            raise TypeError(f"Unsupported operation {op_type}")

    def visit_Constant(self, node):
        return node.n

    def visit_Name(self, node):
        if node.id in self.variables:
            return self.variables[node.id]
        else:
            raise NameError(f"Unknown variable {node.id}")

    def visit_Call(self, node):
        func_name = node.func.id
        if func_name in self.functions:
            args = [self.visit(arg) for arg in node.args]
            return self.functions[func_name](*args)
        else:
            raise NameError(f"Unknown function {func_name}")

    def evaluate(self, expression):
        node = ast.parse(expression, mode='eval')
        return self.visit(node.body)
    

    @staticmethod
    def eval(expr:str,parameters:dict):
        return SafeEvaluator(parameters).evaluate(expr)