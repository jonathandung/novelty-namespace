novelty-namespace
=================

**PyPI package name**: `novelty-namespace <https://pypi.org/project/novelty-namespace>`__

Create a namespace like so::

  import novelty_namespace as nn
  class Namespace(metaclass=nn.NamespaceMeta):
      a = 1
      b = b"b"
      def c(x, y):
          return x + y

Then::

  print(Namespace.a, Namespace.b.decode(), Namespace.c(3, 5), nn.get_name(Namespace))

gives the output ``1 b c 8 Namespace``.

.. toctree::
  :caption: Contents
  :maxdepth: 2

  api

.. toctree::
  :caption: Links
  :hidden:

  GitHub repository <https://github.com/jonathandung/novelty-namespace.git>
  GitHub Pages <https://jonathandung.github.io/novelty-namespace>
  Issue tracker <https://github.com/jonathandung/novelty-namespace/issues>
  PDF documentation <https://app.readthedocs.org/projects/novelty-namespace/downloads/pdf/latest>
  My projects <https://jonathandung.github.io>
