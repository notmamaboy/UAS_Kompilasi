# Tugas Proyek Akhir: Representasi Tahapan Kompilasi
## Konstruksi: Perulangan (*For Loop*)

---

## 1. Pilihan Konstruksi

Konstruksi yang dipilih adalah **perulangan (`for`)**. Berbeda dengan konstruksi kondisi (`if-else`) yang hanya memiliki satu titik percabangan kontrol, `for` loop dipilih karena melibatkan **tiga komponen kontrol berbeda** (inisialisasi, kondisi, update) sekaligus **kontrol alur berulang (backward jump)** — sehingga lebih representatif untuk menunjukkan pemahaman mengenai *labeling* dan *jump instruction* pada tahap generasi kode antara.

---

## 2. Pattern (Pola Sintaks — BNF)

```text
<for_stmt>   ::= "for" "(" <assign> ";" <condition> ";" <assign> ")"
                 "{" { <assign> ";" } "}"

<assign>     ::= <identifier> "=" <expression>

<condition>  ::= <operand> <relop> <operand>

<expression> ::= <operand> [ <arithop> <operand> ]

<operand>    ::= <identifier> | <number>

<relop>      ::= "<" | ">" | "<=" | ">=" | "==" | "!="

<arithop>    ::= "+" | "-" | "*" | "/"
```

**Contoh kalimat valid** sesuai grammar di atas:

```c
for (i = 0; i < 5; i = i + 1) {
    sum = i + 1;
}
```

---

## 3. Implementasi Program

Program diimplementasikan dalam **Python 3**, dibagi menjadi 4 modul yang saling berurutan mengikuti pipeline kompilasi standar. File source code: `compiler.py`.

### 3.1 Tahap Analisis Leksikal (`lexical_analysis`)

* Menggunakan **Regular Expression** (`re.compile` dengan named group) untuk memecah source code menjadi token.
* Setiap token diklasifikasikan ke salah satu tipe: `KEYWORD`, `ID`, `NUMBER`, `OP`, `PUNCT`.
* Karakter yang tidak cocok dengan pola manapun (`MISMATCH`) akan langsung melempar `SyntaxError` — ini mensimulasikan bagaimana lexer nyata (misalnya di GCC/Clang) menolak karakter ilegal sejak awal.

Contoh hasil tokenisasi dari `for (i = 0; i < 5; i = i + 1) { sum = i + 1; }`:

```
<KEYWORD:for> <PUNCT:(> <ID:i> <OP:=> <NUMBER:0> <PUNCT:;>
<ID:i> <OP:<> <NUMBER:5> <PUNCT:;>
<ID:i> <OP:=> <ID:i> <OP:+> <NUMBER:1> <PUNCT:)>
<PUNCT:{> <ID:sum> <OP:=> <ID:i> <OP:+> <NUMBER:1> <PUNCT:;> <PUNCT:}> <EOF>
```

### 3.2 Tahap Analisis Sintaksis (`Parser`)

* Menggunakan teknik **Recursive Descent Parsing**, di mana setiap non-terminal pada grammar (`<for_stmt>`, `<assign>`, `<condition>`, `<expression>`) diimplementasikan sebagai satu method (`parse_for`, `parse_assign`, `parse_condition`, `parse_expression`).
* Setiap method mengonsumsi token sesuai urutan grammar menggunakan method `eat()`, yang akan melempar `ParserError` jika token yang ditemukan tidak sesuai ekspektasi (*syntax error*).
* Hasil akhir tahap ini adalah **Abstract Syntax Tree (AST)**, direpresentasikan lewat class `ForNode`, `Assign`, `BinOp`, `Identifier`, `Number`.

Contoh AST (dalam bentuk tercetak) dari source di atas:

```
For(
  init = i = 0,
  cond = (i < 5),
  update = i = (i + 1),
  body = [ sum = (i + 1) ]
)
```

Secara pohon, strukturnya:

```
            ForNode
        ┌──────┼───────┬─────────┐
      init   condition  update    body
    (i = 0)   (i < 5)  (i=i+1)  [sum = i+1]
```

### 3.3 Tahap Analisis Semantik (`SemanticAnalyzer`)

Melakukan dua jenis pengecekan dasar menggunakan **symbol table** (`dict` nama variabel → tipe data):

1. **Keberadaan variabel** — setiap `Identifier` yang *dibaca* (bukan yang sedang di-assign) wajib sudah tercatat di symbol table. Jika belum, program menolak dengan `SemanticError`.
2. **Kesesuaian tipe data** — pada setiap operasi biner (`BinOp`), tipe operand kiri dan kanan harus sama (contoh: `int` dengan `int`), begitu juga saat re-assignment ke variabel yang sudah ada tipenya.

Tipe data disimpulkan otomatis (*type inference* sederhana): angka tanpa titik desimal → `int`, dengan titik desimal → `float`.

**Contoh kasus ditolak** (dibuktikan lewat eksekusi program, lihat bagian 4):

```c
for (i = 0; i < 5; i = i + 1) {
    sum = sum + i;   // 'sum' belum pernah dideklarasikan sebelumnya
}
```

Output:
```
[SEMANTIC ERROR] Variabel 'sum' digunakan sebelum dideklarasikan.
```

### 3.4 Tahap Generasi Kode Antara / Three-Address Code (`TACGenerator`)

Menerjemahkan AST menjadi **Three-Address Code** menggunakan pola standar penerjemahan loop (mengacu pada pendekatan di *Compilers: Principles, Techniques, and Tools* — "Dragon Book"):

```
<init>
L_start:
    t1 = <condition>
    ifFalse t1 goto L_end
    <body statements>
    <update>
    goto L_start
L_end:
```

* Setiap sub-ekspresi biner (misalnya `i + 1` atau `i < 5`) dipecah menjadi **variabel temporer** (`t1`, `t2`, ...) sesuai prinsip *three-address code*: setiap instruksi maksimal memiliki satu operator dan menyimpan hasilnya ke satu alamat.
* **Label** (`L1`, `L2`, ...) dibuat otomatis untuk menandai titik awal loop dan titik keluar loop, merepresentasikan *backward jump* (`goto L_start`) yang menjadi ciri khas kontrol perulangan.

---

## 4. Hasil Eksekusi Program

### Kasus Valid

**Input:**
```c
for (i = 0; i < 5; i = i + 1) {
    sum = i + 1;
}
```

**Output TAC:**
```
i = 0
L1:
t1 = i < 5
ifFalse t1 goto L2
t2 = i + 1
sum = t2
t3 = i + 1
i = t3
goto L1
L2:
```

**Symbol Table hasil analisis semantik:**
| Variabel | Tipe |
|----------|------|
| i        | int  |
| sum      | int  |

### Kasus Tidak Valid (Semantic Error)

**Input:**
```c
for (i = 0; i < 5; i = i + 1) {
    sum = sum + i;
}
```

**Output:**
```
[SEMANTIC ERROR] Variabel 'sum' digunakan sebelum dideklarasikan.
```

Program berhasil menolak eksekusi sebelum mencapai tahap generasi kode, sesuai perilaku compiler sesungguhnya yang berhenti di tahap semantik ketika ditemukan kesalahan referensi variabel.

---

## 5. Kesimpulan

Program ini membuktikan penerapan empat tahap utama kompilasi secara berurutan dan saling bergantung:

1. **Leksikal** mengubah teks mentah menjadi token yang terstruktur.
2. **Sintaksis** memverifikasi urutan token sesuai grammar dan membentuk AST.
3. **Semantik** memvalidasi makna program (keberadaan variabel & tipe data) di atas AST yang sudah terbentuk.
4. **Generasi Kode** menerjemahkan AST yang valid secara semantik menjadi instruksi Three-Address Code yang siap dioptimasi/dieksekusi pada tahap kompilasi berikutnya.

Setiap tahap **bergantung pada validitas tahap sebelumnya** — bila leksikal gagal, parser tidak akan pernah dijalankan; bila sintaksis gagal, AST tidak akan terbentuk; bila semantik gagal, TAC tidak akan pernah digenerate. Hal ini mencerminkan sifat *pipeline* dari proses kompilasi sesungguhnya.
