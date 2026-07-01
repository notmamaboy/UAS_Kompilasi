"""
=====================================================================
 SIMULASI TAHAPAN KOMPILASI UNTUK KONSTRUKSI PERULANGAN (FOR LOOP)
=====================================================================
Tugas Akhir - Teknik Kompilasi
Konstruksi yang diimplementasikan : Perulangan (for)

Tahapan yang disimulasikan:
  1. Analisis Leksikal   -> lexical_analysis()      -> List[Token]
  2. Analisis Sintaksis  -> Parser.parse_for()       -> AST (ForNode)
  3. Analisis Semantik   -> SemanticAnalyzer.analyze() -> Symbol Table
  4. Generasi Kode Antara -> TACGenerator.gen_for()   -> Three-Address Code
=====================================================================
"""

import re


# =====================================================================
# 1. ANALISIS LEKSIKAL (LEXER)
# =====================================================================

class Token:
    def __init__(self, type_, value):
        self.type = type_
        self.value = value

    def __repr__(self):
        return f"<{self.type}:{self.value}>"


# Definisi pola token menggunakan Regular Expression.
# Urutan penting: pola yang lebih spesifik/panjang harus dicek lebih dulu
# (contoh: '==' harus dicek sebelum '=').
TOKEN_SPEC = [
    ("NUMBER",  r"\d+(\.\d+)?"),          # bilangan bulat / desimal
    ("ID",      r"[A-Za-z_][A-Za-z0-9_]*"),  # identifier / keyword
    ("OP",      r"==|!=|<=|>=|[+\-*/<>=]"),  # operator relasional/aritmatika
    ("PUNCT",   r"[(){};]"),              # simbol pungtuasi
    ("SKIP",    r"[ \t\n]+"),             # spasi/tab/newline (diabaikan)
    ("MISMATCH", r"."),                   # karakter tak dikenal -> error
]

KEYWORDS = {"for"}

_master_pattern = re.compile(
    "|".join(f"(?P<{name}>{pattern})" for name, pattern in TOKEN_SPEC)
)


def lexical_analysis(source_code: str):
    """Memecah source code menjadi deretan token (tokenizing)."""
    tokens = []
    for match in _master_pattern.finditer(source_code):
        kind = match.lastgroup
        value = match.group()

        if kind == "SKIP":
            continue
        if kind == "MISMATCH":
            raise SyntaxError(f"[LEXICAL ERROR] Karakter tidak dikenal: '{value}'")
        if kind == "ID" and value in KEYWORDS:
            kind = "KEYWORD"

        tokens.append(Token(kind, value))

    tokens.append(Token("EOF", None))
    return tokens


# =====================================================================
# 2. ANALISIS SINTAKSIS (PARSER -> AST)
# =====================================================================

class Identifier:
    def __init__(self, name):
        self.name = name

    def __repr__(self):
        return self.name


class Number:
    def __init__(self, value):
        self.value = value

    def __repr__(self):
        return str(self.value)


class BinOp:
    """Merepresentasikan ekspresi biner: left <op> right (misal: i < 5, i + 1)"""
    def __init__(self, op, left, right):
        self.op = op
        self.left = left
        self.right = right

    def __repr__(self):
        return f"({self.left} {self.op} {self.right})"


class Assign:
    """Merepresentasikan statement penugasan: target = expr"""
    def __init__(self, target, expr):
        self.target = target
        self.expr = expr

    def __repr__(self):
        return f"{self.target} = {self.expr}"


class ForNode:
    """Root AST node untuk keseluruhan konstruksi for-loop."""
    def __init__(self, init, condition, update, body):
        self.init = init
        self.condition = condition
        self.update = update
        self.body = body  # list of Assign

    def __repr__(self):
        body_str = "; ".join(str(s) for s in self.body)
        return (f"For(init={self.init}, cond={self.condition}, "
                f"update={self.update}, body=[{body_str}])")


class ParserError(Exception):
    pass


class Parser:
    """
    Grammar (BNF) yang diimplementasikan:

    <for_stmt>  ::= "for" "(" <assign> ";" <condition> ";" <assign> ")"
                    "{" { <assign> ";" } "}"
    <assign>    ::= <identifier> "=" <expression>
    <condition> ::= <operand> <relop> <operand>
    <expression>::= <operand> [ <arithop> <operand> ]
    <operand>   ::= <identifier> | <number>
    <relop>     ::= "<" | ">" | "<=" | ">=" | "==" | "!="
    <arithop>   ::= "+" | "-" | "*" | "/"
    """

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def current(self):
        return self.tokens[self.pos]

    def eat(self, type_=None, value=None):
        tok = self.current()
        if type_ and tok.type != type_:
            raise ParserError(
                f"[SYNTAX ERROR] Diharapkan token bertipe '{type_}', "
                f"ditemukan '{tok.type}' ('{tok.value}')"
            )
        if value and tok.value != value:
            raise ParserError(
                f"[SYNTAX ERROR] Diharapkan '{value}', ditemukan '{tok.value}'"
            )
        self.pos += 1
        return tok

    def parse_operand(self):
        tok = self.current()
        if tok.type == "NUMBER":
            self.eat("NUMBER")
            return Number(tok.value)
        elif tok.type == "ID":
            self.eat("ID")
            return Identifier(tok.value)
        raise ParserError(f"[SYNTAX ERROR] Operand tidak valid: '{tok.value}'")

    def parse_expression(self):
        left = self.parse_operand()
        if self.current().type == "OP" and self.current().value in ("+", "-", "*", "/"):
            op = self.eat("OP").value
            right = self.parse_operand()
            return BinOp(op, left, right)
        return left

    def parse_condition(self):
        left = self.parse_operand()
        op = self.eat("OP").value
        if op not in ("<", ">", "<=", ">=", "==", "!="):
            raise ParserError(f"[SYNTAX ERROR] Operator relasional tidak valid: '{op}'")
        right = self.parse_operand()
        return BinOp(op, left, right)

    def parse_assign(self, expect_semicolon=False):
        target = self.eat("ID").value
        self.eat("OP", "=")
        expr = self.parse_expression()
        if expect_semicolon:
            self.eat("PUNCT", ";")
        return Assign(target, expr)

    def parse_for(self):
        self.eat("KEYWORD", "for")
        self.eat("PUNCT", "(")
        init = self.parse_assign()
        self.eat("PUNCT", ";")
        condition = self.parse_condition()
        self.eat("PUNCT", ";")
        update = self.parse_assign()
        self.eat("PUNCT", ")")
        self.eat("PUNCT", "{")

        body = []
        while self.current().value != "}":
            body.append(self.parse_assign(expect_semicolon=True))

        self.eat("PUNCT", "}")
        self.eat("EOF")
        return ForNode(init, condition, update, body)


# =====================================================================
# 3. ANALISIS SEMANTIK
# =====================================================================

class SemanticError(Exception):
    pass


class SemanticAnalyzer:
    """
    Melakukan dua jenis pengecekan dasar:
      a) Keberadaan variabel (setiap Identifier yang dibaca harus sudah
         pernah dideklarasikan/diberi nilai sebelumnya)
      b) Kesesuaian tipe data pada operasi biner (int vs int, dst)
    """

    def __init__(self):
        self.symbol_table = {}  # nama_variabel -> tipe_data

    def infer_type(self, node):
        if isinstance(node, Number):
            return "float" if "." in node.value else "int"

        if isinstance(node, Identifier):
            if node.name not in self.symbol_table:
                raise SemanticError(
                    f"[SEMANTIC ERROR] Variabel '{node.name}' digunakan "
                    f"sebelum dideklarasikan."
                )
            return self.symbol_table[node.name]

        if isinstance(node, BinOp):
            left_type = self.infer_type(node.left)
            right_type = self.infer_type(node.right)
            if left_type != right_type:
                raise SemanticError(
                    f"[SEMANTIC ERROR] Ketidaksesuaian tipe pada operasi "
                    f"'{node.op}': {left_type} vs {right_type}"
                )
            return left_type

        raise SemanticError("[SEMANTIC ERROR] Node ekspresi tidak dikenali.")

    def check_assign(self, node: Assign):
        expr_type = self.infer_type(node.expr)
        existing_type = self.symbol_table.get(node.target)
        if existing_type is not None and existing_type != expr_type:
            raise SemanticError(
                f"[SEMANTIC ERROR] Variabel '{node.target}' bertipe "
                f"'{existing_type}' tidak bisa diisi nilai bertipe '{expr_type}'."
            )
        self.symbol_table[node.target] = expr_type

    def analyze(self, for_node: ForNode):
        # init boleh mendeklarasikan variabel baru (mis. i = 0)
        self.check_assign(for_node.init)

        # kondisi harus numerik
        cond_type = self.infer_type(for_node.condition)
        if cond_type not in ("int", "float"):
            raise SemanticError("[SEMANTIC ERROR] Kondisi loop harus bertipe numerik.")

        # setiap statement di body wajib memenuhi aturan tipe & deklarasi
        for stmt in for_node.body:
            self.check_assign(stmt)

        # update wajib valid juga
        self.check_assign(for_node.update)

        return self.symbol_table


# =====================================================================
# 4. GENERASI KODE ANTARA (THREE-ADDRESS CODE)
# =====================================================================

class TACGenerator:
    """
    Pola penerjemahan for-loop ke TAC (pola standar buku Dragon Book):

        <init>
    L_start:
        t1 = <condition>
        ifFalse t1 goto L_end
        <body statements>
        <update>
        goto L_start
    L_end:
    """

    def __init__(self):
        self.temp_count = 0
        self.label_count = 0
        self.code = []

    def new_temp(self):
        self.temp_count += 1
        return f"t{self.temp_count}"

    def new_label(self):
        self.label_count += 1
        return f"L{self.label_count}"

    def gen_expr(self, node):
        if isinstance(node, Number):
            return node.value
        if isinstance(node, Identifier):
            return node.name
        if isinstance(node, BinOp):
            left_addr = self.gen_expr(node.left)
            right_addr = self.gen_expr(node.right)
            temp = self.new_temp()
            self.code.append(f"{temp} = {left_addr} {node.op} {right_addr}")
            return temp
        raise Exception("Node ekspresi tidak dikenal saat generasi TAC.")

    def gen_assign(self, node: Assign):
        value_addr = self.gen_expr(node.expr)
        self.code.append(f"{node.target} = {value_addr}")

    def gen_for(self, for_node: ForNode):
        # init
        self.gen_assign(for_node.init)

        label_start = self.new_label()
        label_end = self.new_label()

        self.code.append(f"{label_start}:")
        cond_addr = self.gen_expr(for_node.condition)
        self.code.append(f"ifFalse {cond_addr} goto {label_end}")

        for stmt in for_node.body:
            self.gen_assign(stmt)

        self.gen_assign(for_node.update)
        self.code.append(f"goto {label_start}")
        self.code.append(f"{label_end}:")

        return "\n".join(self.code)


# =====================================================================
# ORKESTRATOR: MENJALANKAN SELURUH PIPELINE KOMPILASI
# =====================================================================

def compile_for_loop(source_code: str, verbose: bool = True):
    if verbose:
        print("=" * 60)
        print("SOURCE CODE:")
        print(source_code.strip())
        print("=" * 60)

    # 1. Leksikal
    tokens = lexical_analysis(source_code)
    if verbose:
        print("\n[1] HASIL ANALISIS LEKSIKAL (TOKEN STREAM)")
        print(tokens)

    # 2. Sintaksis -> AST
    parser = Parser(tokens)
    ast = parser.parse_for()
    if verbose:
        print("\n[2] HASIL ANALISIS SINTAKSIS (AST)")
        print(ast)

    # 3. Semantik
    analyzer = SemanticAnalyzer()
    symbol_table = analyzer.analyze(ast)
    if verbose:
        print("\n[3] HASIL ANALISIS SEMANTIK (SYMBOL TABLE)")
        for var, typ in symbol_table.items():
            print(f"  {var} : {typ}")

    # 4. Generasi TAC
    generator = TACGenerator()
    tac = generator.gen_for(ast)
    if verbose:
        print("\n[4] HASIL GENERASI THREE-ADDRESS CODE (TAC)")
        print(tac)

    return tokens, ast, symbol_table, tac


if __name__ == "__main__":
    # ------------------------------------------------------------
    # CONTOH 1: Program valid
    # ------------------------------------------------------------
    source = """
    for (i = 0; i < 5; i = i + 1) {
        sum = sum + i;
    }
    """
    # Catatan: 'sum' pada contoh di atas akan memicu SemanticError
    # karena belum dideklarasikan. Untuk contoh valid, deklarasikan
    # dahulu di init secara implisit lewat statement pertama:
    source_valid = """
    for (i = 0; i < 5; i = i + 1) {
        sum = i + 1;
    }
    """
    compile_for_loop(source_valid)

    # ------------------------------------------------------------
    # CONTOH 2: Program tidak valid (demonstrasi Semantic Error)
    # ------------------------------------------------------------
    print("\n\n" + "#" * 60)
    print("# DEMONSTRASI ERROR HANDLING (variabel belum dideklarasikan)")
    print("#" * 60)
    try:
        compile_for_loop(source, verbose=True)
    except SemanticError as e:
        print(f"\n>> Program berhasil ditolak oleh Semantic Analyzer:\n>> {e}")
