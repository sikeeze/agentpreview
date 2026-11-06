# Reverb WebSocket server container.
# php:8.4-cli doesn't ship pcntl (required by laravel/reverb signal handling)
# nor phpredis (REDIS_CLIENT=phpredis). Both are compiled in here.
# ponytail: single-stage cli image; add opcache when profiling shows benefit.
FROM php:8.4-cli

RUN apt-get update \
    && apt-get install -y --no-install-recommends libzip-dev unzip \
    && docker-php-ext-install pcntl zip \
    && pecl install redis \
    && docker-php-ext-enable redis \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /var/www/html
