def render_todo(todo):
    mark = "x" if todo.done else " "
    return "[%s] %d %s" % (mark, todo.id, todo.title)


def render_all(todos):
    return "\n".join(render_todo(t) for t in todos)
