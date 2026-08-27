from Scanner import Scanner

if __name__ == "__main__":
    source = 'var x = "hola" + 1.5; // esto es un comentario'
    scanner = Scanner(source)
    tokens = scanner.scan()

    for token in tokens:
        print(token)

    if scanner.errors:
        print("\nErrors found:")
        for line, message in scanner.errors:
            print(f"  [line {line}] {message}")