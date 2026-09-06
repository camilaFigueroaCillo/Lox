from Parser import Parser
from Scanner import Scanner

if __name__ == "__main__":
    source = '''
    fun assert(input, expected) {
        if (input != expected) {
            print "ERROR";
        } else {
            print "OK";
        }
    }
    assert(1, 2);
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
