// Simplify one placed building at a time so small neighbours survive clustering.
#include "meshoptimizer.h"
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <vector>

int main() {
    uint32_t counts[2];
    if (fread(counts, sizeof(uint32_t), 2, stdin) != 2) return 1;
    std::vector<float> positions(3 * size_t(counts[0]));
    std::vector<float> attributes(5 * size_t(counts[0]));
    std::vector<unsigned int> indices(counts[1]), output(counts[1]);
    if (fread(positions.data(), sizeof(float), positions.size(), stdin) != positions.size() ||
        fread(attributes.data(), sizeof(float), attributes.size(), stdin) != attributes.size() ||
        fread(indices.data(), sizeof(uint32_t), indices.size(), stdin) != indices.size()) return 1;
    const size_t target = std::min(indices.size(), std::max<size_t>(120, indices.size() / 18 * 3));
    const float weights[5] = {0.2f,0.2f,0.2f,3.f,3.f};
    const size_t size = meshopt_simplifyWithAttributes(output.data(), indices.data(), indices.size(),
        positions.data(), counts[0], 3 * sizeof(float), attributes.data(), 5 * sizeof(float), weights, 5, nullptr,
        target, 0.05f, meshopt_SimplifyPermissive, nullptr);
    if (!size) return 2;
    return fwrite(output.data(), sizeof(uint32_t), size, stdout) == size ? 0 : 1;
}
