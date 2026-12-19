@nightyScript(
    name="Basic Calculator",
    author="!SO",
    description="A safe arithmetic calculator supporting +, -, *, /, ^, and parentheses.",
    usage="calc <expression>"
)
def calculator():
    import ast
    import operator

    OPS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
    }
    UNARY = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    def _eval_node(node):
        if isinstance(node, ast.Expression):
            return _eval_node(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value
        if isinstance(node, ast.UnaryOp) and type(node.op) in UNARY:
            return UNARY[type(node.op)](_eval_node(node.operand))
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            left = _eval_node(node.left)
            right = _eval_node(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 1000:
                raise ValueError("Exponent too large (max 1000).")
            if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and right == 0:
                raise ZeroDivisionError("Really? Dividing by zero?!")
            return OPS[type(node.op)](left, right)
        raise ValueError("Unsupported operation in expression.")

    @bot.command(
        usage="<expression>",
        description="Perform arithmetic operations (supports parentheses)."
    )
    async def calc(ctx, *, expression: str = ""):
        raw = (expression or "").strip()
        if not raw:
            await ctx.send("🔒 Please enter an expression, e.g. `calc 12 * (5 + 3)`.")
            return
        normalized = re.sub(r"(\d),(\d)", r"\1.\2", raw)
        normalized = normalized.replace("^", "**").replace("×", "*").replace("÷", "/")
        try:
            tree = ast.parse(normalized, mode="eval")
            res = _eval_node(tree)
            if isinstance(res, float) and res.is_integer():
                res_str = str(int(res))
            elif isinstance(res, float):
                res_str = f"{res:.10g}"
            else:
                res_str = str(res)
            await ctx.send(f"🧮 **Result:** `{raw} = {res_str}`")
        except ZeroDivisionError as ze:
            await ctx.send(f"🔒 {ze}")
        except Exception as e:
            await ctx.send(f"🔒 Invalid expression: {e}")

calculator()
