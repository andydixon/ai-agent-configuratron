# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Package version and platform-specific runtime data locations."""

import os

__version__ = "3.0.1"


def data_dir() -> str:
    """Return the compression data directory (savings database, diagnostic history, logs).

    Parsimony keeps all local state under one root (``PARSIMONY_HOME``, default
    ``~/.parsimony``); compression owns the ``compression`` subdirectory.
    """
    from parsimony.runtime.paths import state_root

    return os.path.join(state_root(os.environ), "compression")
