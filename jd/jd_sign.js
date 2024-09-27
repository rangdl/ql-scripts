const { instance } = require('../utils.js')
// const url = "http://192.168.0.200/login/is"
// fetch(url).then(response => {
//   response.text().then(text => {console.log(text)})
//   return response.json()
// }).then(json => {console.log(json)})
// console.log(axios.VERSION)
// axios(url).then(res => {
//   console.log(res.data)
// })
/**
 * 延迟时间
 * @param readDelay '2000' 固定延迟2秒  '2000-5000' 随机延迟2-5秒
 * @param ini
 * @returns {number}
 * @constructor
 */
function wait(readDelay, ini = false) {
  if (!readDelay || readDelay === '0') return 0;
  if (typeof (readDelay) == 'string') {
    readDelay = readDelay.replace(/["＂'＇]/g, ''); //prevent novice
    if (readDelay.indexOf('-') === -1) return parseInt(readDelay) || 0;
    const raw = readDelay.split("-").map(Number);
    const plan = parseInt(Math.random() * (raw[1] - raw[0] + 1) + raw[0], 10);
    if (ini) console.log(`\n初始化随机延迟: 最小${raw[0] / 1000}秒, 最大${raw[1] / 1000}秒`);
    // else console.log(`\n预计等待: ${(plan / 1000).toFixed(2)}秒`);
    return plan;
  } else if (typeof (readDelay) == 'number') {
    return readDelay > 0 ? readDelay : 0;
  } else return 0;
}

// console.log(wait('2000-5000'))
// 我的手机
// const userAgent = 'jdapp;iPhone;13.1.6;;;M/5.0;appBuild/169436;jdSupportDarkMode/0;ef/1;ep/{"ciphertype":5,"cipher":{"ud":"D2Y0CzU5YWHsZJY5DtczDQGyYtc0YtDrCJY2CzY0EWS4ZWPvDwU2Dm==","sv":"CJUkCy4n","iad":""},"ts":1727343123,"hdid":"JM9F1ywUPwflvMIpYPok0tt5k9kW4ArJEU3lfLhxBqw=","version":"1.0.3","appname":"com.360buy.jdmobile","ridx":-1};Mozilla/5.0 (iPhone; CPU iPhone OS 15_3_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148;supportJDSHWK/1;'
const userAgent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36'

// cookie pt_key=xxx;pt_pin=yyy;
function jdSign(ms){
  return new Promise(resolve => {
    setTimeout(()=>{
      const jdSignOpts = {
        url: 'https://api.m.jd.com/client.action',
        headers: {
          Origin: 'https://pro.m.jd.com',
          'User-Agent': userAgent,
          Cookie: 'pt_pin=18713589937_p;pt_key=AAJm9hd_ADBIB8-7mWE72BvIsFh3nvH_wdtnYBXFo2mnOpxff_zciEE0h4srP_bn5GxEr9sSyjY;'
        },
        body: 'functionId=signBeanAct&appid=signed_wh5_ihub'
      }
      instance.post(jdSignOpts.url, jdSignOpts.body, {headers: jdSignOpts.headers}).then(response => {
        const res = response.data, dataText = JSON.stringify(res);
        console.log(res)

        let message = ''
        if (res.code === 0 && res.data.status === 1) { // 成功
          let beanCount = '无'
          if (res.data.dailyAward){
            beanCount = res.data.dailyAward.beanAward.beanCount
          }else if (res.data.continuityAward) {
            beanCount = res.data.continuityAward.beanAward.beanCount
          }else if (dataText.match(/新人签到/)){
            const quantity = dataText.match(/beanCount\":\"(\d+)\".+今天/)
            beanCount = quantity ? quantity[1] : 0
          }
          message = `京东商城-京豆: 成功, 明细: ${beanCount}京豆 🐶`
        }else if (res.code === 3) {
          message = '京东商城-京豆: 失败, 原因: Cookie失效‼️'
        }else if (dataText.match(/跳转至拼图/)){
          message = "京东商城-京豆: 失败, 需要拼图验证 ⚠️"
        }else {
          if (dataText.match(/(已签到|新人签到)/)) {
            message = "京东商城-京豆: 失败, 原因: 已签过 ⚠️"
          } else if (dataText.match(/人数较多|S101/)) {
            message = "京东商城-京豆: 失败, 签到人数较多 ⚠️"
          } else {
            message = "京东商城-京豆: 失败, 原因: 未知 ⚠️"
          }
        }
        console.log(message)
      }).catch(error => console.error())
    }, ms);
  })
}

jdSign(0).then(res => console.log(res))

function JingDongBean(s) {
  return new Promise(resolve => {
    setTimeout(() => {
      const JDBUrl = {
        url: 'https://api.m.jd.com/client.action',
        headers: {
          Cookie: KEY
        },
        body: 'functionId=signBeanIndex&appid=ld'
      };
      $nobyda.post(JDBUrl, function(error, response, data) {
        try {
          if (error) {
            throw new Error(error)
          } else {
            const cc = JSON.parse(data)
            const Details = LogDetails ? "response:\n" + data : '';
            if (cc.code == 3) {
              console.log("\n" + "京东商城-京豆Cookie失效 " + Details)
              merge.JDBean.notify = "京东商城-京豆: 失败, 原因: Cookie失效‼️"
              merge.JDBean.fail = 1
            } else if (data.match(/跳转至拼图/)) {
              merge.JDBean.notify = "京东商城-京豆: 失败, 需要拼图验证 ⚠️"
              merge.JDBean.fail = 1
            } else if (data.match(/\"status\":\"?1\"?/)) {
              console.log("\n" + "京东商城-京豆签到成功 " + Details)
              if (data.match(/dailyAward/)) {
                merge.JDBean.notify = "京东商城-京豆: 成功, 明细: " + cc.data.dailyAward.beanAward.beanCount + "京豆 🐶"
                merge.JDBean.bean = cc.data.dailyAward.beanAward.beanCount
              } else if (data.match(/continuityAward/)) {
                merge.JDBean.notify = "京东商城-京豆: 成功, 明细: " + cc.data.continuityAward.beanAward.beanCount + "京豆 🐶"
                merge.JDBean.bean = cc.data.continuityAward.beanAward.beanCount
              } else if (data.match(/新人签到/)) {
                const quantity = data.match(/beanCount\":\"(\d+)\".+今天/)
                merge.JDBean.bean = quantity ? quantity[1] : 0
                merge.JDBean.notify = "京东商城-京豆: 成功, 明细: " + (quantity ? quantity[1] : "无") + "京豆 🐶"
              } else {
                merge.JDBean.notify = "京东商城-京豆: 成功, 明细: 无京豆 🐶"
              }
              merge.JDBean.success = 1
            } else {
              merge.JDBean.fail = 1
              console.log("\n" + "京东商城-京豆签到失败 " + Details)
              if (data.match(/(已签到|新人签到)/)) {
                merge.JDBean.notify = "京东商城-京豆: 失败, 原因: 已签过 ⚠️"
              } else if (data.match(/人数较多|S101/)) {
                merge.JDBean.notify = "京东商城-京豆: 失败, 签到人数较多 ⚠️"
              } else {
                merge.JDBean.notify = "京东商城-京豆: 失败, 原因: 未知 ⚠️"
              }
            }
          }
        } catch (eor) {
          $nobyda.AnError("京东商城-京豆", "JDBean", eor, response, data)
        } finally {
          resolve()
        }
      })
    }, s)
    if (out) setTimeout(resolve, out + s)
  });
}