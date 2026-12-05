
import inspect
from wenet.utils.context_graph import ContextGraph

print("ContextGraph signature:")
print(inspect.signature(ContextGraph))

print("\nContextGraph source:")
print(inspect.getsource(ContextGraph))
