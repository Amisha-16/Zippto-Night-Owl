import duckdb, re

c = duckdb.connect()
c.execute(open('sql/clean.sql').read())
blocks = re.split(r'-- Q\d+\n', open('sql/questions.sql').read())[1:]
for i, block in enumerate(blocks, 1):
    print(f"\n=== Q{i} ===")
    print(c.execute(block).df().to_string(index=False))