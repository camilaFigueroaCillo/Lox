from Parser import Parser
from Scanner import Scanner

if __name__ == "__main__":
    source = '''
    fun foo() {
        print "hola";
    }

    print 1 + 2 + 3; 
    '''
    scanner = Scanner(source)
    tokens = scanner.scan()

    parser = Parser(tokens)
    expressions = parser.parse()

    for expr in expressions:
        print(expr)

    if parser.errors:
        print("\nErrors found:")
        for line, message in parser.errors:
            print(f"  [line {line}] {message}")
