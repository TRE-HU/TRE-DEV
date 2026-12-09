# Existing pytest and coverage output

December 8, 2026 · `9aeb9b195633f94b1e97995aeb8949a6916c4b24`

Sanitized excerpts copied from the terminal output of the completed, isolated full-suite run. The excerpts omit host-specific paths and the rest of the pytest transcript. [Run command and results](../QA_TEST_RESULTS.md#backend-execution)

```text
collecting ... collected 55 items
```

```text
tests/test_prepare_gate.py::test_processing_requires_prepare_first PASSED [ 50%]
tests/test_prepare_gate.py::test_only_owning_coordinator_or_admin_can_prepare PASSED [ 52%]
```

```text
---------- coverage: platform win32, python 3.13.4-final-0 -----------
Name                            Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------------------------------
app\api\__init__.py                 0      0      0      0   100%
app\api\deps.py                    36      4      6      0    90%   32, 37, 42, 64
app\api\v1\__init__.py             12      0      0      0   100%
app\api\v1\access_requests.py      70      3     10      2    94%   31, 64->67, 141-142
app\api\v1\accounts.py             54      0      4      2    97%   45->47, 81->83
app\api\v1\airlock.py              38      0      0      0   100%
app\api\v1\analysis.py             38      0      0      0   100%
app\api\v1\audit.py                40      0      0      0   100%
app\api\v1\auth.py                168     11     42     11    90%   85, 100, 138->151, 149-150, 168, 178->180, 241, 246-256, 292, 301->303, 344, 361
app\api\v1\datasets.py            165      2     30      3    97%   372, 373->377, 375
app\api\v1\health.py               17      0      0      0   100%
app\api\v1\projects.py             34      0      0      0   100%
app\core\__init__.py                0      0      0      0   100%
app\core\config.py                 56      1      2      1    97%   80
app\core\exceptions.py             41      2      4      2    91%   20, 22
app\core\rate_limit.py             37      5     10      3    79%   31, 37, 54-56
app\core\security.py              123     16     58     15    80%   42->41, 61->exit, 73, 93, 113, 122, 127->133, 129->131, 132, 135, 147-154, 175, 182->191, 184->191, 186
app\main.py                       132      6     48      3    95%   47, 72, 84-88
app\models\__init__.py              0      0      0      0   100%
app\models\entities.py            265      0      0      0   100%
app\schemas\__init__.py             0      0      0      0   100%
app\schemas\accounts.py            48      0      0      0   100%
app\schemas\airlock.py             30      0      0      0   100%
app\schemas\analysis.py            68      0      0      0   100%
app\schemas\audit.py               46      0      0      0   100%
app\schemas\auth.py                28      0      0      0   100%
app\schemas\datasets.py            95      0      0      0   100%
app\schemas\governance.py          77      0      0      0   100%
app\services\__init__.py            0      0      0      0   100%
app\services\accounts.py          230     13     98     14    92%   105, 155, 158->161, 223->229, 257->263, 286->289, 316, 334->342, 338->342, 358-364, 387->389, 391, 414, 439
app\services\airlock.py           175     20     64     17    85%   87, 131, 177, 181, 186, 190, 195, 236, 238, 259, 265, 270, 277, 281, 316, 340, 369-372
app\services\analysis.py          291     22    128     21    90%   59, 63-64, 138, 174, 178, 180, 185->182, 200-201, 207, 261, 282, 284, 310, 312, 335, 336->327, 343, 347, 441, 443, 494, 507
app\services\audit.py             171     12     84     13    90%   74-75, 98, 135, 137, 141, 190->192, 218, 224, 232, 236->239, 249, 324->337, 332-333, 334->337
app\services\governance.py        204     28     82     21    81%   58, 60, 82, 132, 134, 136, 165, 167, 169->177, 175, 179, 186, 220, 296->306, 302->306, 307, 340-358, 376, 382->386, 391->395, 393, 420
app\services\intake.py            443     43    196     36    87%   92, 105, 162-163, 175-176, 186, 202, 204, 216, 226, 229, 285, 324, 328, 399, 450, 452, 459, 470, 526->528, 552, 579->582, 612-613, 620, 648-649, 677, 685-687, 698->702, 700->702, 748, 768-772, 778, 784, 815, 825->821, 860, 867, 870, 876->864, 881->886, 884
app\services\notifications.py      34      0      6      1    98%   19->exit
app\services\processing.py        285     22    154     22    90%   65, 69->71, 74->76, 136, 140, 142->134, 145->143, 165, 187->186, 221, 231-232, 238-239, 272, 313, 347, 351->344, 353->344, 437, 454, 458, 475, 487-492
app\services\seed.py               28      6     14      2    67%   89-94, 100->97
app\services\storage.py           163     22     44      9    82%   39->exit, 40->exit, 41->exit, 42->exit, 71-72, 89, 105-109, 162-171, 182, 203, 215, 226
app\services\translation.py        58      0     24      2    98%   62->exit, 63->exit
---------------------------------------------------------------------------
TOTAL                            3800    238   1108    200    91%

Required test coverage of 85.0% reached. Total coverage: 90.51%
======================= 55 passed, 1 warning in 36.73s ========================
```
