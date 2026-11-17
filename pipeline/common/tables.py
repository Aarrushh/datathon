"""Reading and writing tables on disk.

The only way to read or write an evidence table, a handoff table or one of the four files.
CSV only, with the pandas defaults; the caller passes any extra option through.
"""

import pandas as pd


def read_table(path, **options):
    """Read the CSV table at `path` and return it as a DataFrame. `options` go to pandas.read_csv."""
    return pd.read_csv(path, **options)


def write_table(frame, path, **options):
    """Write the DataFrame `frame` as a CSV table at `path`. `options` go to DataFrame.to_csv."""
    frame.to_csv(path, **options)
