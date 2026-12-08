# Survey: Quality of method names

You will see 20 methods. In each, the real name was hidden. Under every method you get several candidate names (A, B, C...). Rate EVERY candidate on three criteria from 1 (very poor) to 5 (excellent): CLARITY - is the name easy to read and understand? PURPOSE - does the name express what the method is for? ACCURACY - is the name functionally correct, i.e. consistent with what the code really does? Participation is voluntary and anonymous; no personal data is collected. Please do not rate code you wrote.

## Method 1 of 20 (M15, Java)
```java
private boolean _____(final Object value) {
            if (visited == null) {
                return false;
            }
            removeCollected();
            return visited._____(new VisitedReference(value, null));
        }
```

- Name A: `isVisited`
- Name B: `contains`

## Method 2 of 20 (M02, Java)
```java
static void _____(int[] state, int a, int b, int c, int d) {
        state[a] += state[b];
        state[d] = Integer.rotateLeft(state[d] ^ state[a], 16);
        state[c] += state[d];
        state[b] = Integer.rotateLeft(state[b] ^ state[c], 12);
        state[a] += state[b];
        state[d] = Integer.rotateLeft(state[d] ^ state[a], 8);
        state[c] += state[d];
        state[b] = Integer.rotateLeft(state[b] ^ state[c], 7);
    }
```

- Name A: `quarterRound`

## Method 3 of 20 (M21, Java)
```java
public static ExponentialMovingAverage _____(double span) {
        if (!(span >= 1.0) || !Double.isFinite(span)) {
            throw new IllegalArgumentException("The span must be finite and at least 1, but was " + span);
        }
        return ofAlpha(2.0 / (span + 1.0));
    }
```

- Name A: `ofSpan`

## Method 4 of 20 (M24, Python)
```python
def _____(
    eccentricities: list[tuple[int, float]],
) -> tuple[int, float]:
    return max(
        eccentricities,
        key=lambda node_eccentricity: (
            node_eccentricity[1],
            -node_eccentricity[0],
        ),
        default=(-1, float("inf")),
    )
```

- Name A: `get_max_eccentricity_node`
- Name B: `find_peripheral_node`
- Name C: `select_max_eccentricity_node`
- Name D: `find_max_eccentricity_node`

## Method 5 of 20 (M23, Python)
```python
def _____(paths: Iterable[Path]) -> Iterator[Path]:
    for path in paths:
        if path.is_dir():
            yield from sorted(
                candidate
                for candidate in path.rglob("*.py")
                if not any(part.startswith(".") for part in candidate.parent.parts)
            )
        elif path.suffix == ".py" and not any(
            part.startswith(".") for part in path.parent.parts
        ):
            yield path
```

- Name A: `iter_python_files`

## Method 6 of 20 (M22, Java)
```java
public Builder _____(final int maxDepth) {
            if (maxDepth < 0) {
                throw new IllegalArgumentException("maxDepth must not be negative");
            }
            this.maxDepth = maxDepth;
            return asThis();
        }
```

- Name A: `setMaxDepth`
- Name B: `maxDepth`

## Method 7 of 20 (M17, Python)
```python
def _____(self, schema: core_schema.DecimalSchema) -> str:
    max_digits = schema.get('max_digits')
    decimal_places = schema.get('decimal_places')
    allow_inf_nan = schema.get('allow_inf_nan')
    if allow_inf_nan is None:
        allow_inf_nan = self._config.config_dict.get('allow_inf_nan', False)
    if self.mode == 'validation':
        return _decimal_validation_pattern(max_digits, decimal_places, allow_inf_nan)
    else:
        return _decimal_serialization_pattern(max_digits, decimal_places, allow_inf_nan)
```

- Name A: `decimal_schema`
- Name B: `build_decimal_pattern`

## Method 8 of 20 (M19, Python)
```python
def _____(number: int) -> int:
    if number < 0:
        raise ValueError("number must not be negative")
    p = 0
    while number:
        p ^= 1
        number &= number - 1
    return p
```

- Name A: `parity_of_set_bits`
- Name B: `get_parity`
- Name C: `compute_bit_parity`
- Name D: `parity`

## Method 9 of 20 (M12, Python)
```python
def _____(
    cities: dict[int, list[int]],
    chromosomes: list[list[int]],
    best_path: list[int],
    best_distance: float,
) -> tuple[list[float], list[int], float]:
    fitness_matrix = []
    new_best_path = best_path
    new_best_distance = best_distance
    for chromosome in chromosomes:
        total_distance = 0.0
        for i in range(len(chromosome) - 1):
            total_distance += distance(cities[chromosome[i]], cities[chromosome[i + 1]])
        fitness_matrix.append(1 / total_distance)
        if total_distance < new_best_distance:
            new_best_path = chromosome
            new_best_distance = total_distance
    return fitness_matrix, new_best_path, new_best_distance
```

- Name A: `evaluate_population_fitness`
- Name B: `calculate_fitness`
- Name C: `fitness`

## Method 10 of 20 (M26, Java)
```java
private Iterator<Object> _____() {
        final Iterator<Object> iterator = orderedKeys.iterator();
        return new Iterator<Object>() {
            private Object last;
            @Override
            public boolean hasNext() {
                return iterator.hasNext();
            }
            @Override
            public Object next() {
                last = iterator.next();
                return last;
            }
            @Override
            public void remove() {
                synchronized (OrderedProperties.this) {
                    iterator.remove();
                    OrderedProperties.super.remove(last);
                }
            }
        };
    }
```

- Name A: `keyIterator`
- Name B: `orderedKeysIterator`
- Name C: `createOrderedKeyIterator`

## Method 11 of 20 (M06, Python)
```python
def _____(
    centroids: list[list[float]], bandwidth: float
) -> list[list[float]]:
    merged: list[list[float]] = []
    for centroid in centroids:
        if all(
            euclidean_distance(centroid, existing) >= bandwidth for existing in merged
        ):
            merged.append(centroid)
    return merged
```

- Name A: `merge_centroids`
- Name B: `merge_close_centroids`

## Method 12 of 20 (M03, Python)
```python
def _____(func: Callable[_P, Iterator[_T]]) -> Callable[_P, _GeneratorContextManager[_T]]:
    @wraps(func)
    def helper(*args: _P.args, **kwargs: _P.kwargs) -> _GeneratorContextManager[_T]:
        return _GeneratorContextManager(func(*args, **kwargs))
    return helper
```

- Name A: `contextmanager`

## Method 13 of 20 (M27, Python)
```python
def _____(
    node: int,
    color: int,
    graph: list[list[int]],
    num_vertices: int,
    col: list[int],
) -> bool:
    return all(
        not (graph[node][k] == 1 and col[k] == color) for k in range(num_vertices)
    )
```

- Name A: `is_safe`
- Name B: `is_color_valid`
- Name C: `is_color_safe`

## Method 14 of 20 (M04, Python)
```python
def _____(
    term_payment: float, number_of_payments: int, term_interest_rate: float
) -> float:
    annuity_factor = (
        ((1 + term_interest_rate) ** number_of_payments) - 1
    ) / term_interest_rate
    future_value = term_payment * annuity_factor
    return future_value
```

- Name A: `calculate_annuity_future_value`
- Name B: `future_value_of_annuity`
- Name C: `ordinary_annuity_future_value`
- Name D: `future_value_of_ordinary_annuity`

## Method 15 of 20 (M05, Python)
```python
def _____(schema: CoreSchema) -> core_schema.SerSchema:
    if schema['type'] == 'function-plain' or schema['type'] == 'function-wrap':
        if (ser_schema := schema.get('serialization')) is not None:
            return ser_schema
        if schema['type'] == 'function-plain':
            return core_schema.any_schema()
        return _____(schema['schema'])
    return schema
```

- Name A: `as_ser_schema`
- Name B: `get_serialization_schema`
- Name C: `unwrap_function_serialization_schema`

## Method 16 of 20 (M10, Java)
```java
void _____(final boolean padded, final Context context) {
        validateCanonicalPadding(padded, context);
        if (context.strictSeparatorPos != 0 || context.currentLinePos != 0) {
            throw new IllegalArgumentException("Strict decoding: Missing or incomplete final line separator.");
        }
    }
```

- Name A: `validateFinalPaddingAndSeparator`
- Name B: `validateCanonicalEnd`
- Name C: `validateStrictDecodingEnd`
- Name D: `validateStrictEnd`

## Method 17 of 20 (M08, Java)
```java
private static void _____(final Object element, final String name) {
        if (isNaN(element)) {
            throw new IllegalArgumentException(name + " must not be NaN");
        }
    }
```

- Name A: `requireNotNaN`
- Name B: `checkNotNaN`

## Method 18 of 20 (M09, Java)
```java
public static ComplementaryFilter _____(double timeConstant, double samplingInterval) {
        requirePositive(timeConstant, "time constant");
        requirePositive(samplingInterval, "sampling interval");
        return new ComplementaryFilter(timeConstant / (timeConstant + samplingInterval));
    }
```

- Name A: `ofTimeConstant`
- Name B: `fromTimeConstant`
- Name C: `createFromTimeConstant`

## Method 19 of 20 (M28, Java)
```java
public double _____() {
        if (!started) {
            throw new IllegalStateException("The checker has not seen any timestamp yet");
        }
        return _____;
    }
```

- Name A: `getLastTimestamp`
- Name B: `getMaxTimestamp`
- Name C: `lastTimestamp`

## Method 20 of 20 (M20, Java)
```java
public static Date _____(String dateStr) throws ParseException {
    ParsePosition pos = new ParsePosition(0);
    Date date = ISO8601Utils.parse(dateStr, pos);
    int parseEnd = pos.getIndex();
    if (parseEnd != dateStr.length()) {
      throw new ParseException("Failed to fully parse date [" + dateStr + "]", parseEnd);
    }
    return date;
  }
```

- Name A: `parseFully`
- Name B: `parseIso8601Date`
