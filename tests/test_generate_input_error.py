#!/usr/bin/env python
#
# SPDX-FileCopyrightText: 2026 Espressif Systems (Shanghai) CO LTD
# SPDX-License-Identifier: Apache-2.0
#
import os
import tempfile
import types
import unittest
from unittest import mock

from esp_idf_nvs_partition_gen import nvs_partition_gen


class GenerateInputErrorTests(unittest.TestCase):
    def test_input_error_removes_output_after_closing_it(self):
        # Windows refuses to delete a file that is still open (WinError 32).
        # Simulate that semantics: os.remove fails while any fd points at the file.
        real_remove = os.remove

        def windows_remove(path):
            if os.path.isdir('/proc/self/fd'):
                for fd in os.listdir('/proc/self/fd'):
                    try:
                        target = os.readlink(os.path.join('/proc/self/fd', fd))
                    except OSError:
                        continue
                    if target == os.path.abspath(path):
                        raise PermissionError(32, 'file is being used by another process', path)
            return real_remove(path)

        with tempfile.TemporaryDirectory() as tmp:
            bad_csv = os.path.join(tmp, 'bad.csv')
            output = os.path.join(tmp, 'out.bin')
            with open(bad_csv, 'w', encoding='utf8') as f:
                f.write('key,type,encoding,value\n')
                f.write('ns,namespace,,\n')
                f.write('key_longer_than_15,data,u8,1\n')
            args = types.SimpleNamespace(size='0x3000', version=2, output=output, outdir=tmp, input=bad_csv)
            with mock.patch.object(nvs_partition_gen.os, 'remove', windows_remove):
                with self.assertRaises(SystemExit) as ctx:
                    nvs_partition_gen.generate(args)
            self.assertEqual(ctx.exception.code, -2)
            self.assertFalse(os.path.exists(output))


if __name__ == '__main__':
    unittest.main()
