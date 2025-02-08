const axios = require('axios');
const cheerio = require('cheerio');

const serv00_url = 'https://www.serv00.com';
const wx_url= 'https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=a1120ba9-f945-4703-9022-d70226e9a987';
(async () => {
  try {
    const response = await axios.get(serv00_url);
    const $ = cheerio.load(response.data);
    const $btn = $('span.button.is-large.is-flexible')
    const text = $btn.text().match(/(\d+)\s\/\s(\d+)/)[0]
    // 企业微信机器人消息推送
    const data = {msgtype: 'text', text: {
        content: `serv00注册: ${text}\n${serv00_url}`
      }}
    await axios.post(wx_url, data).then(response=>{console.log(response.data.errmsg)})
  } catch (error) {
    console.error('数据获取失败:', error);
  }
})();
