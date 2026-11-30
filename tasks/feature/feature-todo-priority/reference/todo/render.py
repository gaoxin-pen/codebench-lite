def render_todo(todo):
    mark = "x" if todo.done else " "
    prio = getattr(todo, "priority", 3)
    tag = "" if prio == 3 else " (P%d)" % prio
    return "[%s] %d%s %s" % (mark, todo.id, tag, todo.title)


def render_all(todos):
    return "\n".join(render_todo(t) for t in todos)
