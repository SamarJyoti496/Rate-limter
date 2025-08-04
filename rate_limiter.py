import time
from redis import Redis

class RateLimiter:
     def __init__(self, redis_conn: Redis, limit: int, window_sec: int):
          self.redis = redis_conn
          self.limit = limit
          self.window_sec = window_sec

          self.lua_script = """
               local prev_count = tonumber(redis.call('GET', KEYS[1])) or 0
               local curr_count = tonumber(redis.call('GET', KEYS[2])) or 0

               local time_in_curr_window = tonumber(ARGV[3]) % tonumber(ARGV[2])
               local prev_window_weight = (tonumber(ARGV[2]) - time_in_curr_window) / tonumber(ARGV[2])

               local estimated_count = (prev_count * prev_window_weight) + curr_count

               if estimated_count < tonumber(ARGV[1]) then
                    local new_count = redis.call('INCR', KEYS[2])

                    if new_count == 1 then
                         redis.call('EXPIRE', KEYS[2], tonumber(ARGV[2]) * 2)
                    end

                    return 1
               else
                    return 0
               end
               """
          self.script_sha = self.redis.script_load(self.lua_script)

     def is_allowed(self, user_id: str) -> bool:
          current_ts = int(time.time())
          current_window_start_ts = (current_ts // self.window_sec) * self.window_sec
          prev_window_start_ts = current_window_start_ts - self.window_sec

          key_prefix = f"rate_limit:{user_id}"
          prev_window_key = f"{key_prefix}:{prev_window_start_ts}"
          curr_window_key = f"{key_prefix}:{current_window_start_ts}"

          result = self.redis.evalsha(
               self.script_sha,
               2,
               prev_window_key,
               curr_window_key,
               self.limit,
               self.window_sec,
               current_ts
          )

          return bool(result)